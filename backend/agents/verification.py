"""
Verification agent: check claims against RAG. Refuse if unverifiable.
"""
from __future__ import annotations

from typing import Any

from agents.base import BaseAgent, AgentResponse


class VerificationAgent(BaseAgent):
    """
    For each material claim in a finding/report, retrieve and check faithfulness.
    Returns verified=True only when all claims have supporting chunks.
    """

    def run(
        self,
        query: str,
        *,
        engagement_id: str | None = None,
        industry: str | None = None,
        cost_lever: str | None = None,
        claims: list[str] | None = None,
        **kwargs: Any,
    ) -> AgentResponse:
        # If explicit claims provided, verify each
        to_verify = claims if claims else [query]
        premise_results = self.retriever.verify_premises(
            to_verify, engagement_id=engagement_id, industry=industry, cost_lever=cost_lever
        )
        all_ok = all(p.get("verified") for p in premise_results)
        content = (
            "Verification complete. All claims have supporting evidence."
            if all_ok
            else "Some claims could not be verified against the knowledge base. Human review recommended."
        )
        return AgentResponse(
            content=content,
            source_chunks=[
                {"premise": p["premise"], "citation_ids": p["citation_ids"], "verified": p["verified"]}
                for p in premise_results
            ],
            premise_validation=premise_results,
            verified=all_ok,
        )
