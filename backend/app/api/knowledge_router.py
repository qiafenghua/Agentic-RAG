from fastapi import APIRouter, File, UploadFile

from app.schemas.knowledge_schema import KnowledgeDocument, KnowledgeUploadResponse
from app.services.ingestion_service import ingestion_service

router = APIRouter(prefix="/knowledge", tags=["knowledge"])


@router.get("/documents", response_model=list[KnowledgeDocument])
async def list_documents():
    return ingestion_service.list_documents()


@router.post("/upload", response_model=KnowledgeUploadResponse)
async def upload_pdf(file: UploadFile = File(...)):
    return await ingestion_service.ingest_pdf(file)

