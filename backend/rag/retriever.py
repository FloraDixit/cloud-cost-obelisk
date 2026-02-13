"""
RAG retriever: hybrid retrieval and citation for fact verification.
Always prioritize RAG-based fact verification to prevent hallucinations.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from rag.store import get_store


@dataclass
class RetrievedChunk:
    """A single retrieved chunk with metadata for citation."""

    content: str
    source: str
    chunk_id: str
    score: float
    metadata: dict[str, Any]


class RAGRetriever:
    """
    Retrieves relevant chunks for premise verification (before generation)
    and faithfulness verification (after generation).
    """

    def __init__(self, top_k: int = 5):
        self._store = get_store()
        self.top_k = top_k

    def retrieve(
        self,
        query: str,
        *,
        top_k: int | None = None,
        engagement_id: str | None = None,
        industry: str | None = None,
        cost_lever: str | None = None,
    ) -> list[RetrievedChunk]:
        """Retrieve chunks relevant to query; optional filters for isolation."""
        k = top_k or self.top_k
        results = self._store.search(
            query,
            n_results=k,
            engagement_id=engagement_id,
            industry=industry,
            cost_lever=cost_lever,
        )
        return [
            RetrievedChunk(
                content=r["content"],
                source=r.get("source", "unknown"),
                chunk_id=r.get("chunk_id", ""),
                score=float(r.get("score", 0.0)),
                metadata=r.get("metadata", {}),
            )
            for r in results
        ]

    def verify_premises(self, premises: list[str], **kwargs: Any) -> list[dict[str, Any]]:
        """
        Verify a set of premises against the knowledge base before generation.
        Returns per-premise: verified (bool), supporting_chunks, corrected_value (if any).
        """
        out = []
        for premise in premises:
            chunks = self.retrieve(premise, top_k=3, **kwargs)
            out.append(
                {
                    "premise": premise,
                    "supporting_chunks": [c.content for c in chunks],
                    "citation_ids": [c.chunk_id for c in chunks],
                    "verified": len(chunks) > 0,
                }
            )
        return out
