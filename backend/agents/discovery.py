"""
Discovery agent: identify cost levers from client data. RAG grounds in benchmarks.
"""
from __future__ import annotations

from typing import Any

from agents.base import BaseAgent, AgentResponse
from rag.retriever import RetrievedChunk


class DiscoveryAgent(BaseAgent):
    """
    Ingest scope (industry, cost categories), retrieve similar engagements and
    benchmarks, output list of cost levers with evidence. Outcome-linked.
    """

    def run(
        self,
        query: str,
        *,
        engagement_id: str | None = None,
        industry: str | None = None,
        cost_lever: str | None = None,
        **kwargs: Any,
    ) -> AgentResponse:
        # Premise verification: retrieve before generation
        premises = [f"Industrial cost structure for {industry or 'manufacturing'}", query]
        premise_results = self.retriever.verify_premises(
            premises, engagement_id=engagement_id, industry=industry, cost_lever=cost_lever
        )
        context_chunks = self._retrieve_context(
            query, engagement_id=engagement_id, industry=industry, cost_lever=cost_lever
        )
        context = "\n\n".join(c.content for c in context_chunks)
        # In production: call LLM with context + system prompt that forbids unsourced claims
        # Placeholder response with citations
        content = (
            f"Discovery analysis for: {query[:200]}.\n"
            "Cost levers will be listed with supporting evidence from the knowledge base. "
            f"Retrieved {len(context_chunks)} relevant chunks for verification."
        )
        return AgentResponse(
            content=content,
            source_chunks=self._chunks_to_citations(context_chunks),
            premise_validation=premise_results,
            verified=all(p.get("verified") for p in premise_results),
        )
