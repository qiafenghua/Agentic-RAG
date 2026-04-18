import json
from pathlib import Path
from typing import Any

from app.core.settings import get_settings


class MemoryService:
    def __init__(self) -> None:
        self.settings = get_settings()
        Path(self.settings.memory_path).mkdir(parents=True, exist_ok=True)

    def _session_file(self, session_id: str) -> Path:
        return Path(self.settings.memory_path) / f"{session_id}.json"

    def load(self, session_id: str) -> dict[str, Any]:
        session_file = self._session_file(session_id)
        if not session_file.exists():
            return {"summary": "", "recent_turns": []}
        return json.loads(session_file.read_text(encoding="utf-8"))

    def append_turn(self, session_id: str, query: str, answer: str) -> dict[str, Any]:
        memory = self.load(session_id)
        recent_turns = memory.get("recent_turns", [])
        recent_turns.append({"query": query, "answer": answer[:1200]})

        if len(recent_turns) > 6:
            archived = recent_turns[:-4]
            archive_summary = "\n".join(
                f"Q: {item['query']}\nA: {item['answer'][:240]}" for item in archived
            )
            previous_summary = memory.get("summary", "")
            memory["summary"] = f"{previous_summary}\n{archive_summary}".strip()
            recent_turns = recent_turns[-4:]

        memory["recent_turns"] = recent_turns
        self._session_file(session_id).write_text(
            json.dumps(memory, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return memory


memory_service = MemoryService()

