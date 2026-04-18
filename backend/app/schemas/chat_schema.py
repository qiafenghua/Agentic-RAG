from typing import Any, Literal

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    query: str = Field(..., min_length=1, description="用户问题")
    session_id: str = Field(default="default-session", description="会话 ID")
    top_k: int = Field(default=6, ge=3, le=12, description="检索数量")


class SourceSnippet(BaseModel):
    document_id: str
    chunk_id: str
    title: str
    content: str
    score: float
    semantic_score: float
    lexical_score: float
    source_path: str | None = None
    page: int | None = None


class TimelineEvent(BaseModel):
    type: Literal["timeline", "sources", "answer", "done", "error"]
    node: str
    title: str
    detail: str
    status: Literal["running", "completed", "warning", "error"]
    payload: dict[str, Any] = Field(default_factory=dict)
    at: str
