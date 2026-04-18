import operator
from typing import Annotated, Any, TypedDict


class AgentState(TypedDict, total=False):
    session_id: str
    query: str
    top_k: int
    planner: dict[str, Any]
    current_query: str
    rewritten_queries: Annotated[list[str], operator.add]
    retry_count: int
    needs_retry: bool
    tool_required: bool
    retrievals: list[dict[str, Any]]
    citations: list[dict[str, Any]]
    tool_outputs: list[dict[str, Any]]
    compressed_context: str
    answer: str
    memory_summary: str
    timeline: Annotated[list[dict[str, Any]], operator.add]

