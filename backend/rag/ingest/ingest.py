"""
Ingest PDFs and CSVs into the vector store. This is the Source of Truth for RAG.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from rag.chunking import chunk_text
from rag.ingest.csv_loader import load_csv_chunks
from rag.ingest.pdf_loader import load_pdf_text
from rag.store import get_store


def ingest_pdf(
    path: Path,
    *,
    source_label: str | None = None,
    chunk_size: int = 800,
    chunk_overlap: int = 150,
    doc_type: str = "pdf",
    **metadata: str,
) -> dict[str, Any]:
    """
    Ingest a PDF: extract text, chunk, embed, store in ChromaDB.
    Returns counts and chunk IDs.
    """
    text = load_pdf_text(path)
    if not text.strip():
        return {"path": str(path), "chunks_added": 0, "chunk_ids": [], "error": "No text extracted"}

    chunks = chunk_text(text, chunk_size=chunk_size, chunk_overlap=chunk_overlap)
    source = source_label or path.name
    store = get_store()
    meta_per_doc = [{"doc_type": doc_type, "filename": path.name, **metadata} for _ in chunks]
    chunk_ids = store.add(
        chunks,
        source=source,
        metadata_per_doc=meta_per_doc,
    )
    return {"path": str(path), "chunks_added": len(chunk_ids), "chunk_ids": chunk_ids}


def ingest_csv(
    path: Path,
    *,
    source_label: str | None = None,
    max_rows_per_chunk: int = 20,
    doc_type: str = "csv",
    **metadata: str,
) -> dict[str, Any]:
    """
    Ingest a CSV: convert rows to text chunks, embed, store in ChromaDB.
    Returns counts and chunk IDs.
    """
    chunks_list = list(load_csv_chunks(path, max_rows_per_chunk=max_rows_per_chunk))
    if not chunks_list:
        return {"path": str(path), "chunks_added": 0, "chunk_ids": [], "error": "No rows"}

    source = source_label or path.name
    store = get_store()
    meta_per_doc = [{"doc_type": doc_type, "filename": path.name, **metadata} for _ in chunks_list]
    chunk_ids = store.add(
        chunks_list,
        source=source,
        metadata_per_doc=meta_per_doc,
    )
    return {"path": str(path), "chunks_added": len(chunk_ids), "chunk_ids": chunk_ids}


def ingest_file(
    path: Path,
    *,
    source_label: str | None = None,
    **kwargs: Any,
) -> dict[str, Any]:
    """
    Ingest a single file. Dispatches by extension: .pdf -> PDF, .csv -> CSV.
    """
    path = Path(path)
    if not path.exists():
        return {"path": str(path), "chunks_added": 0, "chunk_ids": [], "error": "File not found"}

    suf = path.suffix.lower()
    if suf == ".pdf":
        return ingest_pdf(path, source_label=source_label, **kwargs)
    if suf == ".csv":
        return ingest_csv(path, source_label=source_label, **kwargs)
    return {"path": str(path), "chunks_added": 0, "chunk_ids": [], "error": f"Unsupported format: {suf}"}


def ingest_directory(
    dir_path: Path,
    *,
    extensions: tuple[str, ...] = (".pdf", ".csv"),
    recursive: bool = True,
    **kwargs: Any,
) -> list[dict[str, Any]]:
    """
    Ingest all PDF and CSV files in a directory. Returns one result dict per file.
    """
    dir_path = Path(dir_path)
    if not dir_path.is_dir():
        return [{"path": str(dir_path), "chunks_added": 0, "chunk_ids": [], "error": "Not a directory"}]

    pattern = "**/*" if recursive else "*"
    results = []
    for f in dir_path.glob(pattern):
        if f.is_file() and f.suffix.lower() in extensions:
            results.append(ingest_file(f, **kwargs))
    return results
