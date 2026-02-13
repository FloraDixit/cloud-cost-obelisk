"""
Load text from PDFs for ingestion into the knowledge base (Source of Truth).
"""
from __future__ import annotations

from pathlib import Path
from typing import Iterator


def load_pdf_text(path: Path) -> str:
    """Extract text from a PDF file. Returns concatenated page text."""
    try:
        from pypdf import PdfReader
    except ImportError:
        raise ImportError("pypdf is required for PDF ingestion: pip install pypdf") from None

    reader = PdfReader(str(path))
    parts = []
    for page in reader.pages:
        text = page.extract_text()
        if text:
            parts.append(text)
    return "\n\n".join(parts)


def load_pdf_pages(path: Path) -> Iterator[str]:
    """Yield one string per page (useful for page-level chunking)."""
    try:
        from pypdf import PdfReader
    except ImportError:
        raise ImportError("pypdf is required for PDF ingestion: pip install pypdf") from None

    reader = PdfReader(str(path))
    for page in reader.pages:
        text = page.extract_text()
        if text and text.strip():
            yield text.strip()
