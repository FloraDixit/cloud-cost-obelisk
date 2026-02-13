"""Embedding model for RAG. Default: local sentence-transformers for cost control."""
from __future__ import annotations

from typing import Any

_model: Any = None


def get_embeddings():
    global _model
    if _model is None:
        from sentence_transformers import SentenceTransformer
        from core.config import settings
        _model = SentenceTransformer(settings.embed_model)
    return _model


def embed(texts: list[str]) -> list[list[float]]:
    model = get_embeddings()
    return model.encode(texts, convert_to_numpy=True).tolist()
