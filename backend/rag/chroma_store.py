"""
Chroma-backed vector store with metadata filtering for engagement/industry/lever.
"""
from __future__ import annotations

import uuid
from pathlib import Path
from typing import Any

from rag.embeddings import embed


class ChromaStore:
    COLLECTION = "consultai_kb"

    def __init__(self):
        from core.config import settings
        self.persist_dir = Path(settings.chroma_persist_dir)
        self.persist_dir.mkdir(parents=True, exist_ok=True)
        self._client = None
        self._collection = None

    @property
    def client(self):
        if self._client is None:
            import chromadb
            from chromadb.config import Settings as ChromaSettings
            self._client = chromadb.PersistentClient(
                path=str(self.persist_dir),
                settings=ChromaSettings(anonymized_telemetry=False),
            )
        return self._client

    @property
    def collection(self):
        if self._collection is None:
            self._collection = self.client.get_or_create_collection(
                self.COLLECTION,
                metadata={"description": "ConsultAI RAG knowledge base"},
            )
        return self._collection

    def add(
        self,
        documents: list[str],
        *,
        source: str = "unknown",
        engagement_id: str | None = None,
        industry: str | None = None,
        cost_lever: str | None = None,
        metadata_per_doc: list[dict[str, Any]] | None = None,
    ) -> list[str]:
        """Ingest documents; each doc is one chunk. Returns chunk IDs."""
        ids = [str(uuid.uuid4()) for _ in documents]
        embeddings = embed(documents)
        metadatas = []
        for i, doc in enumerate(documents):
            m = {
                "source": source,
                "engagement_id": engagement_id or "",
                "industry": industry or "",
                "cost_lever": cost_lever or "",
            }
            if metadata_per_doc and i < len(metadata_per_doc):
                m.update(metadata_per_doc[i])
            metadatas.append(m)
        self.collection.add(
            ids=ids,
            embeddings=embeddings,
            documents=documents,
            metadatas=metadatas,
        )
        return ids

    def search(
        self,
        query: str,
        n_results: int = 5,
        engagement_id: str | None = None,
        industry: str | None = None,
        cost_lever: str | None = None,
    ) -> list[dict[str, Any]]:
        """Vector search with optional metadata filters."""
        where: dict[str, Any] = {}
        if engagement_id:
            where["engagement_id"] = engagement_id
        if industry:
            where["industry"] = industry
        if cost_lever:
            where["cost_lever"] = cost_lever

        q_embed = embed([query])[0]
        kwargs = {
            "query_embeddings": [q_embed],
            "n_results": n_results,
            "include": ["documents", "metadatas", "distances"],
        }
        if where:
            kwargs["where"] = where

        result = self.collection.query(**kwargs)
        out = []
        docs = result["documents"][0] if result["documents"] else []
        metas = result["metadatas"][0] if result["metadatas"] else []
        dists = result["distances"][0] if result.get("distances") else []
        ids = result["ids"][0] if result["ids"] else []
        for i, doc in enumerate(docs):
            # Chroma returns L2 distance; lower is better. Convert to simple score for API.
            d = dists[i] if i < len(dists) else 0
            score = 1.0 / (1.0 + d) if d is not None else 0.0
            out.append({
                "content": doc,
                "chunk_id": ids[i] if i < len(ids) else "",
                "source": metas[i].get("source", "unknown") if i < len(metas) else "unknown",
                "score": score,
                "metadata": metas[i] if i < len(metas) else {},
            })
        return out
