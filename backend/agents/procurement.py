"""
Procurement Analysis Agent: Plan → Search → Reason → Self-Correct → Output.

Autonomous pipeline: read client spending CSV, retrieve benchmarks from knowledge_base,
identify >10% waste, verify with inference-time search, output JSON with citations.
"""
from __future__ import annotations

import io
import re
from typing import Any

import pandas as pd
from pydantic import BaseModel, Field

from rag.retriever import RAGRetriever, RetrievedChunk


# ---------- Output schema (JSON with citations) ----------


class CitationRef(BaseModel):
    """Reference to a knowledge_base source."""

    chunk_id: str = Field(..., description="ID of the retrieved chunk")
    source: str = Field(..., description="Filename or source identifier")
    excerpt: str = Field(..., description="Relevant excerpt used as evidence")
    score: float = Field(..., description="Retrieval score")


class SavingsFinding(BaseModel):
    """A single line item with identified savings and evidence."""

    line_item: str = Field(..., description="Description or category of the spend")
    client_spend: float = Field(..., description="Client's current spend (total)")
    benchmark_ref: float | None = Field(None, description="Benchmark rate/price from knowledge base")
    benchmark_note: str | None = Field(None, description="Qualitative benchmark if no numeric ref")
    waste_pct: float = Field(..., description="Estimated waste as fraction (e.g. 0.15 = 15%)")
    potential_savings: float = Field(..., description="Estimated savings in same units as client_spend")
    confidence_pct: float = Field(..., description="Confidence 0-100; below 85% requires expert review")
    citations: list[CitationRef] = Field(default_factory=list, description="Sources for benchmark")
    verification_citations: list[CitationRef] = Field(
        default_factory=list,
        description="Inference-time verification sources",
    )


class ProcurementAnalysisOutput(BaseModel):
    """Structured JSON output for procurement analysis with clear citations."""

    summary: dict[str, Any] = Field(
        default_factory=dict,
        description="Total potential savings, count of findings, etc.",
    )
    findings: list[SavingsFinding] = Field(
        default_factory=list,
        description="Line items with over 10% identified waste",
    )
    all_citations: list[CitationRef] = Field(
        default_factory=list,
        description="Deduplicated list of all data sources used",
    )


# ---------- Helpers ----------


def _parse_spend_value(val: Any) -> float | None:
    """Parse a numeric spend/amount from CSV (handles commas, currency symbols)."""
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return None
    s = str(val).strip().replace(",", "")
    # Remove common currency/unit prefixes/suffixes
    s = re.sub(r"^[\$€£]\s*", "", s)
    s = re.sub(r"\s*[%€\$£]$", "", s)
    try:
        return float(s)
    except ValueError:
        return None


def _extract_benchmark_from_chunk(content: str) -> float | None:
    """Try to extract a single numeric benchmark (price/rate) from retrieved text."""
    # Prefer numbers that look like prices/rates (with optional decimals and separators)
    numbers = re.findall(r"\b(\d{1,3}(?:[.,]\d{3})*(?:[.,]\d+)?|\d+(?:[.,]\d+)?)\s*%?", content)
    for n in numbers:
        n_clean = n.replace(",", "").replace(" ", "")
        if "." in n_clean:
            try:
                v = float(n_clean)
                if 0 < v < 1e12:  # Sanity
                    return v
            except ValueError:
                pass
        try:
            v = float(n_clean.replace(",", "."))
            if 0 < v < 1e12:
                return v
        except ValueError:
            pass
    return None


def _chunk_to_citation_ref(c: RetrievedChunk) -> CitationRef:
    return CitationRef(
        chunk_id=c.chunk_id,
        source=c.source,
        excerpt=(c.content[:800] + "..." if len(c.content) > 800 else c.content),
        score=round(c.score, 4),
    )


# ---------- Agent ----------


class ProcurementAnalysisAgent:
    """
    Autonomous Procurement Analysis agent:
    1. Plan: Read client spending CSV.
    2. Search: Retrieve market benchmarks from knowledge_base.
    3. Reason: Identify line items with over 10% waste.
    4. Self-Correct: Inference-time search to verify market rates before finalizing.
    5. Output: JSON of identified savings with citations to data sources.
    """

    WASTE_THRESHOLD = 0.10  # 10%

    def __init__(self, top_k: int = 8):
        self.retriever = RAGRetriever(top_k=top_k)

    def _infer_csv_columns(self, df: pd.DataFrame) -> tuple[str, str]:
        """Infer description and spend columns from common names."""
        cols = [c.lower().strip() for c in df.columns]
        desc_candidates = ["item", "description", "category", "line_item", "vendor", "product", "name"]
        spend_candidates = ["amount", "spend", "total", "cost", "price", "value", "spend_amount", "total_spend"]
        desc_col = None
        for d in desc_candidates:
            for i, c in enumerate(cols):
                if d in c or c in d:
                    desc_col = df.columns[i]
                    break
            if desc_col is not None:
                break
        if desc_col is None:
            desc_col = df.columns[0]
        spend_col = None
        for s in spend_candidates:
            for i, c in enumerate(cols):
                if s in c or c in s:
                    spend_col = df.columns[i]
                    break
            if spend_col is not None:
                break
        if spend_col is None:
            # First numeric column
            for col in df.columns:
                if pd.api.types.is_numeric_dtype(df[col]):
                    spend_col = col
                    break
        if spend_col is None:
            spend_col = df.columns[-1] if len(df.columns) > 1 else df.columns[0]
        return desc_col, spend_col

    def run(
        self,
        query: str | None = None,
        *,
        csv_content: str | bytes | None = None,
        csv_path: str | None = None,
        engagement_id: str | None = None,
        industry: str | None = None,
        waste_threshold: float = WASTE_THRESHOLD,
        **kwargs: Any,
    ) -> ProcurementAnalysisOutput:
        """
        Execute the full pipeline. Pass either csv_content (string or bytes) or csv_path.

        Client CSV should have at least: a description column (item, description, category, etc.)
        and a spend column (amount, spend, total, cost, price). Amounts are parsed as numbers.
        """
        # --- 1. Plan: Read client spending CSV ---
        if csv_path:
            df = pd.read_csv(csv_path)
        elif csv_content is not None:
            if isinstance(csv_content, bytes):
                csv_content = csv_content.decode("utf-8", errors="replace")
            df = pd.read_csv(io.StringIO(csv_content))
        else:
            raise ValueError("Provide either csv_content or csv_path")

        if df.empty:
            return ProcurementAnalysisOutput(
                summary={"total_potential_savings": 0, "findings_count": 0, "message": "No rows in CSV"},
            )

        desc_col, spend_col = self._infer_csv_columns(df)
        all_citation_refs: dict[str, CitationRef] = {}
        findings: list[SavingsFinding] = []

        for _, row in df.iterrows():
            line_item = str(row.get(desc_col, "")).strip() or "(unnamed)"
            spend_val = _parse_spend_value(row.get(spend_col))
            if spend_val is None or spend_val <= 0:
                continue

            # --- 2. Search: Retrieve market benchmarks from knowledge_base ---
            search_query = f"market benchmark price rate for {line_item}"
            if industry:
                search_query = f"{industry} {search_query}"
            chunks = self.retriever.retrieve(
                search_query,
                top_k=self.retriever.top_k,
                engagement_id=engagement_id,
                industry=industry,
            )

            # Pick best numeric benchmark from chunks (lowest reasonable = market rate)
            benchmark_val: float | None = None
            benchmark_note: str | None = None
            primary_citations: list[CitationRef] = []
            for c in chunks:
                primary_citations.append(_chunk_to_citation_ref(c))
                all_citation_refs[c.chunk_id] = _chunk_to_citation_ref(c)
                if benchmark_val is None:
                    b = _extract_benchmark_from_chunk(c.content)
                    if b is not None and b < spend_val:
                        benchmark_val = b
                        benchmark_note = c.content[:200].replace("\n", " ")
                else:
                    b = _extract_benchmark_from_chunk(c.content)
                    if b is not None and b < spend_val and (benchmark_val is None or b < benchmark_val):
                        benchmark_val = b
                        benchmark_note = c.content[:200].replace("\n", " ")
            if not primary_citations and chunks:
                benchmark_note = "Benchmark described in source (no numeric extracted); review citations."

            # --- 3. Reason: Identify line items with over 10% waste ---
            waste_pct = 0.0
            potential_savings = 0.0
            if benchmark_val is not None and benchmark_val < spend_val:
                waste_pct = (spend_val - benchmark_val) / spend_val
                potential_savings = spend_val - benchmark_val
            elif benchmark_note and chunks:
                # No numeric benchmark: assume 10%+ waste if we have any benchmark text (conservative flag)
                waste_pct = waste_threshold
                potential_savings = spend_val * waste_threshold

            if waste_pct < waste_threshold:
                continue

            # --- 4. Self-Correct: Inference-time search to verify current market rates ---
            verify_query = f"current market rate price for {line_item} verification"
            if industry:
                verify_query = f"{industry} {verify_query}"
            verify_chunks = self.retriever.retrieve(
                verify_query,
                top_k=3,
                engagement_id=engagement_id,
                industry=industry,
            )
            verification_citations = [_chunk_to_citation_ref(c) for c in verify_chunks]
            for c in verify_chunks:
                all_citation_refs[c.chunk_id] = _chunk_to_citation_ref(c)
                # Optionally refine benchmark with verification
                b = _extract_benchmark_from_chunk(c.content)
                if b is not None and b < spend_val and (benchmark_val is None or b < benchmark_val):
                    benchmark_val = b
                    waste_pct = (spend_val - b) / spend_val
                    potential_savings = spend_val - b

            # Confidence from citation strength (avg retrieval score * 100); numeric benchmark boosts it
            all_scores = [c.score for c in primary_citations] + [c.score for c in verification_citations]
            avg_score = (sum(all_scores) / len(all_scores)) * 100 if all_scores else 50.0
            if benchmark_val is not None:
                confidence_pct = min(100.0, avg_score + 15)  # numeric benchmark adds confidence
            else:
                confidence_pct = min(100.0, avg_score)

            findings.append(
                SavingsFinding(
                    line_item=line_item,
                    client_spend=round(spend_val, 2),
                    benchmark_ref=round(benchmark_val, 2) if benchmark_val is not None else None,
                    benchmark_note=benchmark_note,
                    waste_pct=round(waste_pct, 4),
                    potential_savings=round(potential_savings, 2),
                    confidence_pct=round(confidence_pct, 1),
                    citations=primary_citations,
                    verification_citations=verification_citations,
                ),
            )

        total_savings = sum(f.potential_savings for f in findings)
        summary = {
            "total_potential_savings": round(total_savings, 2),
            "findings_count": len(findings),
            "waste_threshold_pct": round(waste_threshold * 100, 1),
        }

        # --- 5. Output: JSON with citations ---
        return ProcurementAnalysisOutput(
            summary=summary,
            findings=findings,
            all_citations=list(all_citation_refs.values()),
        )
