#!/usr/bin/env python3
"""
Ingest the knowledge_base directory into the vector store (ChromaDB).

This populates the Source of Truth so that search_knowledge.py and the API
can retrieve grounded evidence before answering.

Usage:
  # From repo root (backend venv active, PYTHONPATH=backend):
  python scripts/ingest_knowledge_base.py
  python scripts/ingest_knowledge_base.py --path knowledge_base/benchmarks
  python scripts/ingest_knowledge_base.py --path knowledge_base/contracts --no-recursive

Environment:
  PYTHONPATH=backend (or run from backend with PYTHONPATH=.)
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parent.parent
_BACKEND = _REPO_ROOT / "backend"
if _BACKEND.is_dir() and str(_BACKEND) not in sys.path:
    sys.path.insert(0, str(_BACKEND))


def main() -> int:
    parser = argparse.ArgumentParser(description="Ingest knowledge_base (PDFs/CSVs) into the vector store.")
    parser.add_argument(
        "--path",
        type=str,
        default="knowledge_base",
        help="Path to directory (default: knowledge_base)",
    )
    parser.add_argument(
        "--no-recursive",
        action="store_true",
        help="Do not recurse into subdirectories",
    )
    args = parser.parse_args()

    base = _REPO_ROOT / args.path.strip().lstrip("/")
    if not base.is_dir():
        print(f"Error: not a directory: {base}", file=sys.stderr)
        return 1

    try:
        from rag.ingest import ingest_directory
    except ImportError as e:
        print("Error: Run from repo root with PYTHONPATH=backend", file=sys.stderr)
        raise SystemExit(1) from e

    results = ingest_directory(base, recursive=not args.no_recursive)
    total = sum(r.get("chunks_added", 0) for r in results)
    for r in results:
        status = f"{r.get('chunks_added', 0)} chunks" if r.get("chunks_added") else f"skip: {r.get('error', '?')}"
        print(f"  {r.get('path', '?')} -> {status}")
    print(f"\nTotal chunks added: {total}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
