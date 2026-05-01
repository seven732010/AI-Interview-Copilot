"""LangChain-based vector retrieval for candidates and recruitment knowledge."""

from __future__ import annotations

from pathlib import Path
from typing import Iterable

from langchain_community.embeddings import FakeEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document
from openai import OpenAI

from app.config import settings
from app.models import EvidenceItem


class OpenAIEmbeddingAdapter:
    """Minimal embedding adapter compatible with LangChain FAISS."""

    def __init__(self) -> None:
        kwargs = {"api_key": settings.openai_api_key}
        if settings.openai_base_url:
            kwargs["base_url"] = settings.openai_base_url
        self._client = OpenAI(**kwargs)

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        response = self._client.embeddings.create(model=settings.embedding_model, input=texts)
        return [item.embedding for item in response.data]

    def embed_query(self, text: str) -> list[float]:
        return self.embed_documents([text])[0]


class VectorService:
    """Manage candidate and knowledge vector stores."""

    def _embeddings(self):
        if settings.demo_mode:
            return FakeEmbeddings(size=256)
        if settings.openai_api_key:
            try:
                return OpenAIEmbeddingAdapter()
            except Exception:
                return FakeEmbeddings(size=256)
        return FakeEmbeddings(size=256)

    def _collection_path(self, collection_name: str) -> Path:
        return Path(settings.vector_dir) / collection_name

    def _load_store(self, collection_name: str) -> FAISS | None:
        path = self._collection_path(collection_name)
        if not path.exists():
            return None
        return FAISS.load_local(
            str(path),
            self._embeddings(),
            allow_dangerous_deserialization=True,
        )

    def _save_store(self, collection_name: str, store: FAISS) -> None:
        path = self._collection_path(collection_name)
        path.parent.mkdir(parents=True, exist_ok=True)
        store.save_local(str(path))

    def index_documents(self, collection_name: str, documents: Iterable[Document]) -> None:
        """Split and persist documents into a FAISS collection."""

        docs = list(documents)
        if not docs:
            return
        split_docs = self._split_documents(docs)
        store = self._load_store(collection_name)
        if store is None:
            store = FAISS.from_documents(split_docs, self._embeddings())
        else:
            store.add_documents(split_docs)
        self._save_store(collection_name, store)

    def similarity_search(self, collection_name: str, query: str, top_k: int = 4) -> list[EvidenceItem]:
        """Search a collection and return recruiter-friendly snippets."""

        store = self._load_store(collection_name)
        if store is None:
            return []
        docs = store.similarity_search(query, k=top_k)
        return [
            EvidenceItem(
                title=doc.metadata.get("title", doc.metadata.get("source_name", "未命名资料")),
                snippet=doc.page_content[:260],
                source_type=doc.metadata.get("source_type", "unknown"),
            )
            for doc in docs
        ]

    @staticmethod
    def _split_documents(documents: list[Document]) -> list[Document]:
        """Split long documents without importing the full LangChain splitter stack."""

        chunks: list[Document] = []
        for document in documents:
            text = document.page_content
            start = 0
            while start < len(text):
                end = min(start + settings.chunk_size, len(text))
                chunk_text = text[start:end]
                chunks.append(Document(page_content=chunk_text, metadata=dict(document.metadata)))
                if end >= len(text):
                    break
                start = max(0, end - settings.chunk_overlap)
        return chunks


vector_service = VectorService()
