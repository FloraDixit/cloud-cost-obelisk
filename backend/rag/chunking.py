"""
Chunking for ingestion. Splits long documents into overlapping chunks for embedding.
"""
from __future__ import annotations


def chunk_text(
    text: str,
    *,
    chunk_size: int = 800,
    chunk_overlap: int = 150,
    separators: tuple[str, ...] = ("\n\n", "\n", ". ", " "),
) -> list[str]:
    """
    Split text into chunks with overlap. Prefer splitting on separators.
    """
    if not text or not text.strip():
        return []
    text = text.strip()
    if len(text) <= chunk_size:
        return [text]

    chunks: list[str] = []
    start = 0

    while start < len(text):
        end = start + chunk_size
        if end >= len(text):
            chunks.append(text[start:].strip())
            break

        # Try to break on last occurrence of any separator in this segment
        segment = text[start:end]
        split_at = -1
        for sep in separators:
            pos = segment.rfind(sep)
            if pos > chunk_size // 2:  # avoid tiny chunks
                split_at = pos
                break
        if split_at >= 0:
            end = start + split_at + (len(separators[0]) if separators else 0)
        else:
            end = start + chunk_size

        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        start = end - chunk_overlap if (end - start) > chunk_overlap else end

    return chunks
