from typing import Any

from langgraph.graph import END, START, StateGraph

from app.core.settings import get_settings
from app.graph.state_schema import AgentState
from app.services.hybrid_search_service import hybrid_search_service
from app.services.llm_service import llm_service
from app.services.memory_service import memory_service
from app.services.tool_service import tool_service

settings = get_settings()


async def planner_node(state: AgentState) -> dict[str, Any]:
    memory = memory_service.load(state["session_id"])
    decision = await llm_service.plan_query(state["query"], memory.get("summary", ""))
    return {
        "planner": decision,
        "current_query": decision["query_candidates"][0] if decision["query_candidates"] else state["query"],
        "memory_summary": memory.get("summary", ""),
        "timeline": [
            llm_service.build_timeline_event(
                node="planner",
                title="完成问题规划",
                detail=f"意图={decision['intent']}，候选检索词={decision['query_candidates'][:2]}",
            )
        ],
    }


async def retriever_node(state: AgentState) -> dict[str, Any]:
    if not state["planner"].get("should_retrieve", True):
        return {
            "retrievals": [],
            "citations": [],
            "tool_required": state["planner"].get("should_use_tools", False),
            "needs_retry": False,
            "timeline": [
                llm_service.build_timeline_event(
                    node="retriever",
                    title="跳过知识库检索",
                    detail="规划器判断当前问题主要依赖工具处理。",
                    status="warning",
                )
            ],
        }

    retrievals = hybrid_search_service.search(state["current_query"], top_k=state["top_k"])
    top_score = retrievals[0]["score"] if retrievals else 0.0
    should_retry = top_score < settings.relevance_threshold and state.get("retry_count", 0) < settings.max_retrieval_retries

    if should_retry:
        rewritten_query = await llm_service.rewrite_query(state["query"], retrievals)
        return {
            "retrievals": retrievals,
            "current_query": rewritten_query,
            "rewritten_queries": [rewritten_query],
            "retry_count": state.get("retry_count", 0) + 1,
            "needs_retry": True,
            "timeline": [
                llm_service.build_timeline_event(
                    node="retriever",
                    title="触发自适应重检索",
                    detail=f"最高相关度 {top_score:.2f} 低于阈值，重写查询为：{rewritten_query}",
                    status="warning",
                    payload={"top_score": top_score, "rewritten_query": rewritten_query},
                )
            ],
        }

    tool_required = state["planner"].get("should_use_tools", False) or (
        top_score < settings.relevance_threshold and state.get("retry_count", 0) >= settings.max_retrieval_retries
    )
    return {
        "retrievals": retrievals,
        "citations": retrievals[:4],
        "needs_retry": False,
        "tool_required": tool_required,
        "timeline": [
            llm_service.build_timeline_event(
                node="retriever",
                title="完成混合检索",
                detail=f"召回 {len(retrievals)} 条片段，最高相关度 {top_score:.2f}",
                payload={"results": retrievals[:4]},
            )
        ],
    }


async def tools_node(state: AgentState) -> dict[str, Any]:
    outputs = await tool_service.run_tools(state["query"], state["planner"])
    return {
        "tool_outputs": outputs,
        "timeline": [
            llm_service.build_timeline_event(
                node="tools",
                title="完成工具调用",
                detail=f"共执行 {len(outputs)} 个工具",
                payload={"tools": [item["tool_name"] for item in outputs]},
            )
        ],
    }


async def synthesizer_node(state: AgentState) -> dict[str, Any]:
    compressed_context = await llm_service.compress_context(
        query=state["query"],
        retrievals=state.get("retrievals", []),
        tool_outputs=state.get("tool_outputs", []),
        memory_summary=state.get("memory_summary", ""),
    )
    answer = await llm_service.synthesize_answer(
        query=state["query"],
        compressed_context=compressed_context,
        citations=state.get("citations", []),
        tool_outputs=state.get("tool_outputs", []),
        memory_summary=state.get("memory_summary", ""),
    )
    memory_service.append_turn(state["session_id"], state["query"], answer)
    return {
        "compressed_context": compressed_context,
        "answer": answer,
        "timeline": [
            llm_service.build_timeline_event(
                node="synthesizer",
                title="完成答案综合",
                detail="已完成上下文压缩、答案生成与会话记忆写回。",
                payload={"citations": state.get("citations", [])},
            )
        ],
    }


def route_after_retrieval(state: AgentState) -> str:
    if state.get("needs_retry"):
        return "retriever"
    if state.get("tool_required"):
        return "tools"
    return "synthesizer"


def build_agent_graph():
    graph = StateGraph(AgentState)
    graph.add_node("planner", planner_node)
    graph.add_node("retriever", retriever_node)
    graph.add_node("tools", tools_node)
    graph.add_node("synthesizer", synthesizer_node)

    graph.add_edge(START, "planner")
    graph.add_edge("planner", "retriever")
    graph.add_conditional_edges(
        "retriever",
        route_after_retrieval,
        {
            "retriever": "retriever",
            "tools": "tools",
            "synthesizer": "synthesizer",
        },
    )
    graph.add_edge("tools", "synthesizer")
    graph.add_edge("synthesizer", END)
    return graph.compile()


agent_graph = build_agent_graph()

