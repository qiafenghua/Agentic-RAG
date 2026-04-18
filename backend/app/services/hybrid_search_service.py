import hashlib
import re
from pathlib import Path
from typing import Any

import chromadb
from rank_bm25 import BM25Okapi

from app.core.settings import get_settings

try:
    from langchain_openai import OpenAIEmbeddings
except Exception:  # pragma: no cover
    OpenAIEmbeddings = None


class HybridSearchService:
    def __init__(self) -> None:
        self.settings = get_settings()
        Path(self.settings.chroma_path).mkdir(parents=True, exist_ok=True)
        self.client = chromadb.PersistentClient(path=self.settings.chroma_abs_path)
        self.collection = self.client.get_or_create_collection(
            name="knowledge_base",
            metadata={"hnsw:space": "cosine"},
        )
        self._bm25: BM25Okapi | None = None
        self._bm25_entries: list[dict[str, Any]] = []
        self.refresh_lexical_index()

    def _get_embedding_model(self):
        # 向量模型统一遵循 OpenAI API 规范，可接官方服务或兼容网关。
        if not self.settings.embedding_api_key or not OpenAIEmbeddings:
            return None

        return OpenAIEmbeddings(
            api_key=self.settings.embedding_api_key,
            base_url=self.settings.embedding_base_url,
            model=self.settings.embedding_model,
        )

    def _fallback_embedding(self, text: str, dimensions: int = 256) -> list[float]:
        # 未配置向量模型时，使用稳定哈希向量兜底，便于本地演示流程。
        digest = hashlib.sha256(text.encode("utf-8")).digest()
        vector = [0.0] * dimensions
        for index in range(dimensions):
            byte_value = digest[index % len(digest)]
            vector[index] = (byte_value / 255.0) * 2 - 1
        return vector

    def _embed_documents(self, texts: list[str]) -> list[list[float]]:
        embedding_model = self._get_embedding_model()
        if embedding_model is None:
            return [self._fallback_embedding(text) for text in texts]
        return embedding_model.embed_documents(texts)

    def _embed_query(self, text: str) -> list[float]:
        embedding_model = self._get_embedding_model()
        if embedding_model is None:
            return self._fallback_embedding(text)
        return embedding_model.embed_query(text)

    def tokenize(self, text: str) -> list[str]:
        return re.findall(r"[\w\u4e00-\u9fff]+", text.lower())

    def refresh_lexical_index(self) -> None:
        records = self.collection.get(include=["documents", "metadatas"])
        documents = records.get("documents", []) or []
        metadatas = records.get("metadatas", []) or []
        ids = records.get("ids", []) or []
        self._bm25_entries = []

        for chunk_id, content, metadata in zip(ids, documents, metadatas):
            self._bm25_entries.append(
                {
                    "chunk_id": chunk_id,
                    "content": content,
                    "metadata": metadata,
                }
            )

        if not self._bm25_entries:
            self._bm25 = None
            return

        tokenized_corpus = [self.tokenize(item["content"]) for item in self._bm25_entries]
        self._bm25 = BM25Okapi(tokenized_corpus)

    def index_chunks(self, chunks: list[dict[str, Any]]) -> None:
        if not chunks:
            return

        ids = [item["chunk_id"] for item in chunks]
        documents = [item["content"] for item in chunks]
        metadatas = [
            {
                "document_id": item["document_id"],
                "title": item["title"],
                "page": item["page"],
                "source_path": item["source_path"],
                "chunk_index": item["chunk_index"],
            }
            for item in chunks
        ]
        embeddings = self._embed_documents(documents)
        self.collection.upsert(
            ids=ids,
            documents=documents,
            metadatas=metadatas,
            embeddings=embeddings,
        )
        self.refresh_lexical_index()

    def list_documents(self) -> list[dict[str, Any]]:
        records = self.collection.get(include=["metadatas"])
        grouped: dict[str, dict[str, Any]] = {}
        for metadata in records.get("metadatas", []) or []:
            document_id = metadata["document_id"]
            if document_id not in grouped:
                grouped[document_id] = {
                    "document_id": document_id,
                    "title": metadata["title"],
                    "source_path": metadata["source_path"],
                    "chunks": 0,
                }
            grouped[document_id]["chunks"] += 1
        return list(grouped.values())

    def search(self, query: str, top_k: int = 6) -> list[dict[str, Any]]:
        semantic_hits = self.collection.query(
            query_embeddings=[self._embed_query(query)],
            n_results=top_k * 2,
            include=["documents", "metadatas", "distances"],
        )
        merged: dict[str, dict[str, Any]] = {}

        documents = semantic_hits.get("documents", [[]])[0]
        metadatas = semantic_hits.get("metadatas", [[]])[0]
        distances = semantic_hits.get("distances", [[]])[0]
        ids = semantic_hits.get("ids", [[]])[0]

        for chunk_id, content, metadata, distance in zip(ids, documents, metadatas, distances):
            semantic_score = max(0.0, 1 - float(distance))
            merged[chunk_id] = {
                "document_id": metadata["document_id"],
                "chunk_id": chunk_id,
                "title": metadata["title"],
                "content": content,
                "source_path": metadata["source_path"],
                "page": metadata.get("page"),
                "semantic_score": semantic_score,
                "lexical_score": 0.0,
            }

        if self._bm25 and self._bm25_entries:
            lexical_scores = self._bm25.get_scores(self.tokenize(query))
            max_lexical = max(lexical_scores) if len(lexical_scores) else 1.0
            for entry, lexical_score in zip(self._bm25_entries, lexical_scores):
                chunk_id = entry["chunk_id"]
                normalized_score = float(lexical_score) / max(max_lexical, 1.0)
                if chunk_id not in merged:
                    metadata = entry["metadata"]
                    merged[chunk_id] = {
                        "document_id": metadata["document_id"],
                        "chunk_id": chunk_id,
                        "title": metadata["title"],
                        "content": entry["content"],
                        "source_path": metadata["source_path"],
                        "page": metadata.get("page"),
                        "semantic_score": 0.0,
                        "lexical_score": normalized_score,
                    }
                else:
                    merged[chunk_id]["lexical_score"] = normalized_score

        results: list[dict[str, Any]] = []
        for item in merged.values():
            total_score = (
                item["semantic_score"] * self.settings.semantic_weight
                + item["lexical_score"] * self.settings.lexical_weight
            )
            item["score"] = round(total_score, 4)
            results.append(item)

        results.sort(key=lambda item: item["score"], reverse=True)
        return results[:top_k]


hybrid_search_service = HybridSearchService()
