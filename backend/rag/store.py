"""
Vector + document store for RAG. Isolated per engagement/tenant where required.
"""
from __future__ import annotations

from typing import Any

# Lazy init to avoid loading heavy libs at import
_store: Any = None


def get_store():
    global _store
    if _store is None:
        from rag.chroma_store import ChromaStore
        _store = ChromaStore()
    return _store


def get_embedding_model():
    """Lazy load embedding model (can be swapped for OpenAI etc.)."""
    from rag.embeddings import get_embeddings
    return get_embeddings()
