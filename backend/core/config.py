"""ConsultAI backend configuration. Outcome-based, RAG-first."""
from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="CONSULTAI_", env_file=".env")

    # API
    api_host: str = "0.0.0.0"
    api_port: int = 8000

    # LLM (one primary; agents can override)
    llm_provider: str = "openai"
    openai_api_key: str | None = None
    anthropic_api_key: str | None = None
    llm_model: str = "gpt-4o-mini"

    # RAG & Knowledge Base (Source of Truth)
    embed_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    chroma_persist_dir: str = "./data/chroma"
    rag_top_k: int = 5
    rag_verify_after_generate: bool = True
    knowledge_base_dir: str | None = None  # Abs path to /knowledge_base; default resolved from cwd

    # Outcome tracking
    outcome_currency: str = "EUR"


settings = Settings()
