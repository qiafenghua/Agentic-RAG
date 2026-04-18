from fastapi import APIRouter
from fastapi.responses import StreamingResponse

from app.graph.agent_graph import agent_graph
from app.schemas.chat_schema import ChatRequest
from app.utils.sse_formatter import format_sse

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("/stream")
async def stream_chat(request: ChatRequest) -> StreamingResponse:
    initial_state = {
        "session_id": request.session_id,
        "query": request.query,
        "top_k": request.top_k,
        "retry_count": 0,
        "rewritten_queries": [],
        "tool_outputs": [],
        "timeline": [],
    }

    async def event_generator():
        try:
            async for chunk in agent_graph.astream(initial_state, stream_mode="updates"):
                for node_name, node_update in chunk.items():
                    for event in node_update.get("timeline", []):
                        yield format_sse("timeline", event)
                    if node_update.get("citations"):
                        yield format_sse(
                            "sources",
                            {
                                "type": "sources",
                                "node": node_name,
                                "title": "返回来源片段",
                                "detail": f"当前返回 {len(node_update['citations'])} 条来源",
                                "status": "completed",
                                "payload": {"items": node_update["citations"]},
                                "at": node_update["timeline"][-1]["at"] if node_update.get("timeline") else "",
                            },
                        )
                    if node_update.get("answer"):
                        yield format_sse(
                            "answer",
                            {
                                "type": "answer",
                                "node": node_name,
                                "title": "输出最终答案",
                                "detail": "Agent 已完成回答。",
                                "status": "completed",
                                "payload": {"content": node_update["answer"]},
                                "at": node_update["timeline"][-1]["at"] if node_update.get("timeline") else "",
                            },
                        )
        except Exception as exc:
            yield format_sse(
                "error",
                {
                    "type": "error",
                    "node": "system",
                    "title": "Agent 执行失败",
                    "detail": str(exc),
                    "status": "error",
                    "payload": {},
                    "at": "",
                },
            )
        yield format_sse(
            "done",
            {
                "type": "done",
                "node": "system",
                "title": "流式传输完成",
                "detail": "本轮 Agent 执行结束。",
                "status": "completed",
                "payload": {},
                "at": "",
            },
        )

    return StreamingResponse(event_generator(), media_type="text/event-stream")
