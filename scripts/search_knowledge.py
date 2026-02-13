#!/usr/bin/env python3
"""
Search the Knowledge Base (Source of Truth) before answering.

Use this script to query the vector store (ChromaDB) so that AI or analysts
only answer from retrieved evidence, preventing hallucinations.

Usage:
  # From repo root (backend venv active, PYTHONPATH=backend):
  python scripts/search_knowledge.py "What is the typical energy cost share in manufacturing?"
  python scripts/search_knowledge.py "benchmark labor cost" --top-k 10
  python scripts/search_knowledge.py "contract renewal terms" --doc-type pdf

Environment:
  Run from ConsultAI root with PYTHONPATH=backend so that core, rag, and store resolve.
  Ensure the backend has been run at least once (or run ingest) so ChromaDB exists.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

# Allow running from repo root: add backend to path if needed
_REPO_ROOT = Path(__file__).resolve().parent.parent
_BACKEND = _REPO_ROOT / "backend"
if _BACKEND.is_dir() and str(_BACKEND) not in sys.path:
    sys.path.insert(0, str(_BACKEND))


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Search the Knowledge Base (Source of Truth) before answering."
    )
    parser.add_argument(
        "query",
        nargs="?",
        default="",
        help="Search query (e.g. a question or topic)",
    )
    parser.add_argument(
        "--top-k",
        type=int,
        default=5,
        help="Number of chunks to return (default: 5)",
    )
    parser.add_argument(
        "--doc-type",
        choices=["pdf", "csv", ""],
        default="",
        help="Filter by doc type (pdf or csv); default: no filter",
    )
    parser.add_argument(
        "--source",
        type=str,
        default="",
        help="Filter by source filename (substring match)",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output raw JSON for piping",
    )
    args = parser.parse_args()

    if not args.query.strip():
        parser.print_help()
        return 0

    try:
        from rag.store import get_store
    except ImportError as e:
        print("Error: Run from repo root with PYTHONPATH=backend", file=sys.stderr)
        print("  e.g. PYTHONPATH=backend python scripts/search_knowledge.py 'your query'", file=sys.stderr)
        raise SystemExit(1) from e

    store = get_store()
    results = store.search(args.query, n_results=args.top_k)

    if args.doc_type:
        results = [r for r in results if r.get("metadata", {}).get("doc_type") == args.doc_type]
    if args.source:
        results = [r for r in results if args.source.lower() in r.get("source", "").lower()]

    if args.json:
        import json
        print(json.dumps({"query": args.query, "chunks": results}, indent=2))
        return 0

    # Human-readable output
    print("Source of Truth — retrieved chunks (use these to ground answers)\n")
    print(f"Query: {args.query}\n")
    for i, r in enumerate(results, 1):
        print(f"--- Chunk {i} (score: {r.get('score', 0):.3f}, source: {r.get('source', '?')}) ---")
        print(r.get("content", "")[:1200])
        if len(r.get("content", "")) > 1200:
            print("...")
        print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
