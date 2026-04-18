from functools import lru_cache
from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Agentic RAG Studio API"
    api_prefix: str = "/api"
    chat_base_url: str | None = None
    chat_api_key: str | None = None
    chat_model: str = "gpt-4.1-mini"
    embedding_base_url: str | None = None
    embedding_api_key: str | None = None
    embedding_model: str = "text-embedding-3-large"
    tavily_api_key: str | None = None
    chroma_path: str = "data/chroma"
    uploads_path: str = "data/uploads"
    memory_path: str = "data/memory"
    relevance_threshold: float = 0.42
    max_retrieval_retries: int = 2
    allowed_origins: list[str] = Field(default_factory=lambda: ["http://localhost:3000"])
    max_context_characters: int = 12000
    semantic_weight: float = 0.6
    lexical_weight: float = 0.4

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    @field_validator("allowed_origins", mode="before")
    @classmethod
    def parse_allowed_origins(cls, value):
        if isinstance(value, str):
            return [item.strip() for item in value.split(",") if item.strip()]
        return value

    @property
    def chroma_abs_path(self) -> str:
        return str(Path(self.chroma_path).resolve())


@lru_cache
def get_settings() -> Settings:
    return Settings()
