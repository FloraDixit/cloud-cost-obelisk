# ConsultAI

**Vertical AI-native consulting for Industrial Cost Reduction.** We replace the traditional consulting pyramid with a lean **Obelisk model**: few senior humans, AI agents for discovery and analysis, **outcome-based automation**, and **RAG-based fact verification** to prevent hallucinations.

## Principles

- **Obelisk model** — Lean team + AI agents; deliverables tied to outcomes (cost saved, waste reduced), not billable hours.
- **RAG-first** — Every claim is grounded in retrieved evidence; premise verification before generation, faithfulness verification after.
- **Outcome-based automation** — Engagements define targets; agents propose and quantify only levers that map to those outcomes.

## Repo layout

```
ConsultAI/
├── docs/             # ARCHITECTURE.md (Obelisk, RAG, outcome-based)
├── knowledge_base/   # Source of Truth: benchmarks/, contracts/ (PDFs, CSVs)
├── backend/          # Python: agents, RAG ingest, FastAPI
├── dashboard/        # Next.js: engagements, findings, levers, runbooks, audit
├── scripts/         # ingest_knowledge_base.py, search_knowledge.py
└── README.md
```

## Quick start

### Backend (Python)

```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate  # or .venv\Scripts\activate on Windows
pip install -r requirements.txt
export PYTHONPATH=.
uvicorn api.main:app --reload --host 0.0.0.0 --port 8000
```

Optional: copy `.env.example` to `.env` and set `CONSULTAI_OPENAI_API_KEY` (or other LLM keys) if you add LLM-backed agents.

### Dashboard (Next.js)

```bash
cd dashboard
npm install
npm run dev
```

Open [http://localhost:3000](http://localhost:3000). The dashboard proxies `/api/backend/*` to the Python API.

### Knowledge Base (Source of Truth)

1. **Ingest** PDFs and CSVs (industrial benchmarks, contracts) into the vector store:
   ```bash
   cd backend && source .venv/bin/activate && PYTHONPATH=. python ../scripts/ingest_knowledge_base.py
   # Or ingest a subfolder: ... ingest_knowledge_base.py --path knowledge_base/benchmarks
   ```
   Or use the API: `POST /ingest/file` (upload) or `POST /ingest/path` with a path under `knowledge_base/`.

2. **Search before answering** (so the AI only uses retrieved evidence):
   ```bash
   PYTHONPATH=backend python scripts/search_knowledge.py "What is the typical energy cost share?"
   python scripts/search_knowledge.py "benchmark labor cost" --top-k 10 --doc-type csv
   ```

## Architecture

See **[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)** for:

- Obelisk model and outcome-based automation
- RAG pipeline (premise + faithfulness verification)
- Backend agents (Discovery, Quantification, Recommendation, Verification, Runbook)
- Dashboard sections and audit trail
- Security and data isolation

## Tech stack

| Layer     | Stack |
|----------|--------|
| Backend  | Python 3.11, FastAPI, ChromaDB, sentence-transformers (RAG) |
| Dashboard| Next.js 14 (App Router), TypeScript, Tailwind CSS |
