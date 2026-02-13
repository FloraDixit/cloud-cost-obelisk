# Knowledge Base — Source of Truth

This directory holds the **Source of Truth** for ConsultAI: industrial benchmarks, contracts, and reference data used to ground AI answers and prevent hallucinations.

## Structure

- **`benchmarks/`** — PDF and CSV files for industry benchmarks (cost structures, KPIs, norms).
- **`contracts/`** — PDF and CSV files for contracts, tariffs, and commercial terms (anonymize if needed).

Place PDFs and CSVs in these folders, then run ingestion via the backend API or ingest script. The content is chunked, embedded, and stored in the vector store (ChromaDB) so agents **search this data before answering**.

## Supported formats

| Format | Use case |
|--------|----------|
| PDF    | Reports, contracts, benchmark documents |
| CSV    | Tabular benchmarks, price lists, KPI data |

## Ingestion

- **API**: `POST /ingest/file` (upload) or `POST /ingest/path` (path relative to `knowledge_base/`).
- **CLI**: From repo root: `PYTHONPATH=backend python scripts/ingest_knowledge_base.py --path knowledge_base/benchmarks`.

Do not commit large binaries or sensitive data; use `.gitignore` for raw files if needed.
