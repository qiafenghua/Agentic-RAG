from datetime import datetime
from textwrap import dedent
from typing import Any

from pydantic import BaseModel, Field

from app.core.settings import get_settings

try:
    from langchain_openai import ChatOpenAI
except Exception:  # pragma: no cover
    ChatOpenAI = None


class PlannerDecisionModel(BaseModel):
    intent: str = Field(description="用户意图")
    should_retrieve: bool = Field(description="是否需要知识库检索")
    should_use_tools: bool = Field(description="是否需要调用外部工具")
    should_use_web_search: bool = Field(description="是否需要调用 Tavily 搜索")
    should_run_python: bool = Field(description="是否需要执行 Python 代码")
    should_scrape_url: bool = Field(description="是否需要抓取网页内容")
    summary_strategy: str = Field(description="摘要压缩策略")
    query_candidates: list[str] = Field(description="候选检索查询")


class LLMService:
    def __init__(self) -> None:
        self.settings = get_settings()

    def _get_chat_model(self):
        # 对话模型统一遵循 OpenAI API 规范，可兼容官方或代理服务。
        if not self.settings.chat_api_key or not ChatOpenAI:
            return None

        return ChatOpenAI(
            api_key=self.settings.chat_api_key,
            base_url=self.settings.chat_base_url,
            model=self.settings.chat_model,
            temperature=0.1,
        )

    async def plan_query(self, query: str, memory_summary: str) -> dict[str, Any]:
        model = self._get_chat_model()
        if model is None:
            timely_keywords = ["最新", "现在", "today", "current", "news", "近期"]
            python_keywords = ["python", "代码", "计算", "脚本", "执行"]
            lowered_query = query.lower()
            has_url = "http://" in lowered_query or "https://" in lowered_query
            return {
                "intent": "knowledge_qa",
                "should_retrieve": True,
                "should_use_tools": any(word in lowered_query for word in timely_keywords) or has_url,
                "should_use_web_search": any(word in lowered_query for word in timely_keywords),
                "should_run_python": any(word in lowered_query for word in python_keywords),
                "should_scrape_url": has_url,
                "summary_strategy": "hierarchical",
                "query_candidates": [query],
            }

        structured_model = model.with_structured_output(PlannerDecisionModel)
        prompt = dedent(
            f"""
            你是 Agentic RAG 的 Planner，请基于用户问题和会话摘要输出结构化决策。

            会话摘要：
            {memory_summary or "暂无"}

            用户问题：
            {query}

            决策要求：
            1. 默认优先知识库检索。
            2. 涉及实时信息、显式 URL、网页内容时允许调用工具。
            3. query_candidates 提供 1 到 3 个更适合检索的表达。
            4. summary_strategy 优先输出 hierarchical 或 compress。
            """
        ).strip()
        decision = await structured_model.ainvoke(prompt)
        return decision.model_dump()

    async def rewrite_query(self, query: str, retrievals: list[dict[str, Any]]) -> str:
        model = self._get_chat_model()
        if model is None:
            titles = " ".join(item["title"] for item in retrievals[:2] if item.get("title"))
            return f"{query} {titles}".strip()

        evidence = [
            {
                "title": item["title"],
                "score": round(item["score"], 3),
                "preview": item["content"][:180],
            }
            for item in retrievals[:4]
        ]
        prompt = dedent(
            f"""
            请把下面问题改写成更适合知识库检索的查询。

            要求：
            1. 保留专业术语、缩写和产品名。
            2. 如果召回偏弱，补充同义词、上下位词和限定词。
            3. 只返回一行新的检索语句，不要解释。

            原问题：
            {query}

            当前召回摘要：
            {evidence}
            """
        ).strip()
        response = await model.ainvoke(prompt)
        return response.content.strip()

    async def compress_context(
        self,
        query: str,
        retrievals: list[dict[str, Any]],
        tool_outputs: list[dict[str, Any]],
        memory_summary: str,
    ) -> str:
        merged_parts: list[str] = []
        if memory_summary:
            merged_parts.append(f"会话记忆：{memory_summary}")
        for item in retrievals[:6]:
            merged_parts.append(f"[{item['title']}] {item['content'][:1200]}")
        for tool in tool_outputs[:4]:
            merged_parts.append(f"[工具:{tool['tool_name']}] {tool['content'][:1200]}")

        raw_context = "\n\n".join(merged_parts)
        if len(raw_context) <= self.settings.max_context_characters:
            return raw_context

        model = self._get_chat_model()
        if model is None:
            return raw_context[: self.settings.max_context_characters]

        prompt = dedent(
            f"""
            请将以下上下文压缩成适合回答问题的多层摘要。

            约束：
            1. 保留术语、时间、数字和出处标记。
            2. 优先保留与问题直接相关的信息。
            3. 输出简洁，可直接用于后续回答生成。

            用户问题：
            {query}

            上下文：
            {raw_context}
            """
        ).strip()
        response = await model.ainvoke(prompt)
        return response.content

    async def synthesize_answer(
        self,
        query: str,
        compressed_context: str,
        citations: list[dict[str, Any]],
        tool_outputs: list[dict[str, Any]],
        memory_summary: str,
    ) -> str:
        model = self._get_chat_model()
        citation_marks = "\n".join(
            f"[S{index}] {item['title']} - 第 {item.get('page') or 1} 页"
            for index, item in enumerate(citations, start=1)
        )
        tool_marks = "\n".join(
            f"- {tool['tool_name']}: {tool['summary']}" for tool in tool_outputs[:4]
        )

        if model is None:
            lines = [
                "## 回答",
                f"围绕“{query}”整理到的核心信息如下：",
                compressed_context[:1800],
            ]
            if citation_marks:
                lines.extend(["", "## 来源", citation_marks])
            if tool_marks:
                lines.extend(["", "## 工具补充", tool_marks])
            return "\n".join(lines)

        prompt = dedent(
            f"""
            你是企业级 Agentic RAG 的 Synthesizer，请基于知识库、工具结果和会话记忆回答用户问题。

            输出要求：
            1. 使用 Markdown。
            2. 结论先行，再分点说明。
            3. 引用来源时使用 [S1] [S2] 标记。
            4. 如果信息不足，要明确说明缺口。
            5. 不要暴露内部推理，仅输出对用户有价值的过程摘要和结果。

            用户问题：
            {query}

            会话记忆：
            {memory_summary or "暂无"}

            压缩上下文：
            {compressed_context}

            可引用来源：
            {citation_marks or "暂无"}

            工具补充：
            {tool_marks or "暂无"}
            """
        ).strip()
        response = await model.ainvoke(prompt)
        return response.content

    def build_timeline_event(
        self,
        *,
        node: str,
        title: str,
        detail: str,
        status: str = "completed",
        event_type: str = "timeline",
        payload: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        return {
            "type": event_type,
            "node": node,
            "title": title,
            "detail": detail,
            "status": status,
            "payload": payload or {},
            "at": datetime.utcnow().isoformat(),
        }


llm_service = LLMService()
