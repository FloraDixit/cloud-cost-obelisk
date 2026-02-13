# ConsultAI Backend

Python backend for the Obelisk model: agents, RAG pipeline, and FastAPI.

## Run

From repo root:

```bash
# Create venv and install
cd backend && python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# Optional: set CONSULTAI_* in .env (e.g. CONSULTAI_OPENAI_API_KEY)

# From backend directory so imports resolve
export PYTHONPATH=.
uvicorn api.main:app --reload --host 0.0.0.0 --port 8000
```

From project root:

```bash
PYTHONPATH=backend uvicorn api.main:app --reload --app-dir backend
```

## Endpoints

- `GET /health` — Health check
- `POST /agents/discovery` — Discovery agent (cost levers, RAG-grounded)
- `POST /agents/verify` — Verification agent (claim verification)
- `GET /verify/retrieve` — Direct RAG retrieval (Source of Truth search)
- `POST /agents/procurement/analyze` — **Procurement Analysis agent**: upload client spending CSV; Plan → Search (knowledge_base benchmarks) → Reason (>10% waste) → Self-Correct (inference-time verification) → JSON savings with citations
- `POST /agents/cloud-auditor/analyze` — **Cloud Cost Auditor**: upload AWS CUR, Azure, GCP data; confidence scoring (data availability); inference-time 2026 pricing verification (RAG); drains + commitment recommendations with suggested Terraform/CLI (HITL)
- `GET /agents/cloud-auditor/audit-trail` — **Audit trail** for Cloud Cost Auditor (optional: run_id, status filter)
- `POST /agents/cloud-auditor/audit/{id}/approve` — **Safe Execution gate**: human Approve (command may then be executed by user)
- `POST /agents/cloud-auditor/audit/{id}/reject` — Reject recommendation
- `PATCH /agents/cloud-auditor/audit/{id}/modify` — Modify suggested action or command before approving
- `GET /agents/cloud-auditor/command-center-summary` — **Cloud Savings Command Center**: total annualized savings identified, savings approved by human, pending count, strategic (Obelisk) items
- `POST /ingest/file` — Upload a PDF or CSV to ingest into the knowledge base
- `POST /ingest/path` — Ingest by path relative to `knowledge_base/` (e.g. `benchmarks` or `contracts/file.csv`)
- `GET /ingest/status` — Knowledge base path and availability

All agent responses include `source_chunks` and `premise_validation` for fact verification. Ingested PDFs/CSVs become the Source of Truth; search before answering via the script or `/verify/retrieve`.
