"""
Load CSV data as text for ingestion into the knowledge base (Source of Truth).
"""
from __future__ import annotations

from pathlib import Path
from typing import Iterator

import pandas as pd


def load_csv_chunks(
    path: Path,
    *,
    max_rows_per_chunk: int = 20,
    include_header: bool = True,
) -> Iterator[str]:
    """
    Read CSV and yield text chunks. Each chunk is a table-like text block
    (header + rows) for embedding. Handles industrial benchmarks and tabular contracts.
    """
    try:
        df = pd.read_csv(path)
    except Exception as e:
        raise ValueError(f"Failed to read CSV {path}: {e}") from e

    if df.empty:
        return

    # Normalize column names for consistent text
    df = df.astype(str).fillna("")
    header = " | ".join(df.columns.tolist())
    rows = df.values.tolist()

    start = 0
    while start < len(rows):
        end = min(start + max_rows_per_chunk, len(rows))
        block_rows = rows[start:end]
        lines = [header] if include_header else []
        for row in block_rows:
            lines.append(" | ".join(row))
        chunk_text = "\n".join(lines)
        if chunk_text.strip():
            yield chunk_text
        start = end
