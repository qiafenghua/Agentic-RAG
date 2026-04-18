import uuid
from pathlib import Path

from fastapi import UploadFile

from app.core.settings import get_settings
from app.services.document_parser_service import document_parser_service
from app.services.hybrid_search_service import hybrid_search_service


class IngestionService:
    def __init__(self) -> None:
        self.settings = get_settings()
        Path(self.settings.uploads_path).mkdir(parents=True, exist_ok=True)

    async def ingest_pdf(self, upload: UploadFile) -> dict:
        document_id = str(uuid.uuid4())
        target_path = Path(self.settings.uploads_path) / f"{document_id}-{upload.filename}"
        content = await upload.read()
        target_path.write_bytes(content)

        pages = document_parser_service.extract_pdf_pages(str(target_path))
        chunks = self._build_chunks(
            document_id=document_id,
            title=upload.filename,
            source_path=str(target_path),
            pages=pages,
        )
        hybrid_search_service.index_chunks(chunks)
        return {
            "document_id": document_id,
            "title": upload.filename,
            "chunks": len(chunks),
            "pages": len(pages),
            "message": "文档已完成解析并写入知识库。",
        }

    def list_documents(self) -> list[dict]:
        return hybrid_search_service.list_documents()

    def _build_chunks(
        self,
        *,
        document_id: str,
        title: str,
        source_path: str,
        pages: list[dict],
    ) -> list[dict]:
        chunks: list[dict] = []
        chunk_size = 900
        overlap = 180

        for page in pages:
            text = (page["text"] or "").strip()
            if not text:
                continue
            cursor = 0
            chunk_index = 0
            while cursor < len(text):
                end = cursor + chunk_size
                chunk_text = text[cursor:end]
                chunks.append(
                    {
                        "document_id": document_id,
                        "chunk_id": f"{document_id}::{page['page']}::{chunk_index}",
                        "title": title,
                        "content": chunk_text,
                        "source_path": source_path,
                        "page": page["page"],
                        "chunk_index": chunk_index,
                    }
                )
                cursor += chunk_size - overlap
                chunk_index += 1
        return chunks


ingestion_service = IngestionService()

