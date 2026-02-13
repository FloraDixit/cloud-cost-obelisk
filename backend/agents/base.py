"""
Base agent: LLM calls with RAG context. All agents must cite sources.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from pydantic import BaseModel
from rag.retriever import RAGRetriever, RetrievedChunk


class AgentResponse(BaseModel):
    """Structured response with citations for fact verification."""

    content: str
    source_chunks: list[dict[str, Any]]
    premise_validation: list[dict[str, Any]] | None = None
    verified: bool = False


class BaseAgent(ABC):
    """Agents use RAG before/after generation to prevent hallucinations."""

    def __init__(self, top_k: int = 5):
        self.retriever = RAGRetriever(top_k=top_k)

    def _retrieve_context(
        self,
        query: str,
        engagement_id: str | None = None,
        industry: str | None = None,
        cost_lever: str | None = None,
    ) -> list[RetrievedChunk]:
        return self.retriever.retrieve(
            query,
            engagement_id=engagement_id,
            industry=industry,
            cost_lever=cost_lever,
        )

    def _chunks_to_citations(self, chunks: list[RetrievedChunk]) -> list[dict[str, Any]]:
        return [
            {"chunk_id": c.chunk_id, "source": c.source, "content": c.content[:500], "score": c.score}
            for c in chunks
        ]

    @abstractmethod
    def run(
        self,
        query: str,
        *,
        engagement_id: str | None = None,
        industry: str | None = None,
        cost_lever: str | None = None,
        **kwargs: Any,
    ) -> AgentResponse:
        """Execute agent; return response with source_chunks and verification."""
        ...
