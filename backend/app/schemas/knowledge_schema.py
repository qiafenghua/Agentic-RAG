from pydantic import BaseModel


class KnowledgeDocument(BaseModel):
    document_id: str
    title: str
    chunks: int
    source_path: str


class KnowledgeUploadResponse(BaseModel):
    document_id: str
    title: str
    chunks: int
    pages: int
    message: str

