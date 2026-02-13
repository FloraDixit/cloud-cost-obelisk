# ConsultAI — Vertical AI-Native Industrial Cost Reduction

## Vision

Replace the traditional consulting pyramid with a **lean Obelisk model**: few senior humans at the top, AI agents doing discovery and analysis, outcome-based automation, and RAG-first fact verification to prevent hallucinations.

---

## 1. The Obelisk Model

| Traditional pyramid | Obelisk model |
|---------------------|---------------|
| Many juniors, few partners | Few domain experts + AI agents |
| Billable hours, deliverables | **Outcome-based**: cost saved, waste reduced |
| Manual analysis, slide decks | Automated discovery → verified recommendations |
| Knowledge in heads | Knowledge in RAG + runbooks |

**Principles:**
- **Outcome-based automation**: Every agent and workflow is tied to measurable cost/savings outcomes, not just reports.
- **RAG-first**: No recommendation or number is surfaced without retrieval-backed verification.
- **Human-in-the-loop at apex**: Experts validate high-impact decisions; agents handle discovery, quantification, and drafting.

---

## 2. System Architecture (High Level)

```
┌─────────────────────────────────────────────────────────────────────────┐
│                        NEXT.JS DASHBOARD                                 │
│  Engagements │ Findings │ Cost Levers │ Runbooks │ Audit Trail          │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                     API GATEWAY (FastAPI)                                │
│  /engagements  /findings  /agents  /verify  /runbooks                    │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
        ┌───────────────────────────┼───────────────────────────┐
        ▼                           ▼                           ▼
┌───────────────┐           ┌───────────────┐           ┌───────────────┐
│ ORCHESTRATOR │           │ RAG PIPELINE  │           │ OUTCOME       │
│ (Agent flow) │◄─────────►│ (Fact verify) │           │ TRACKING      │
└───────────────┘           └───────────────┘           └───────────────┘
        │                           │
        │                   ┌───────┴───────┐
        │                   │ Vector Store  │  Knowledge: benchmarks,
        │                   │ + Doc Store   │  playbooks, client data
        │                   └───────────────┘
        ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                     PYTHON AGENTS                                        │
│  Discovery │ Quantification │ Recommendation │ Verification │ Runbook   │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## 3. RAG-Based Fact Verification (Anti-Hallucination)

**Rule:** Every numeric claim, benchmark, or recommendation must be traceable to retrieved evidence.

### 3.1 Two-Layer Verification

1. **Premise verification (before generation)**  
   - Parse user/agent query into **premises** (e.g. “Industry X typically has 15% energy cost share”).  
   - Retrieve from knowledge base and **validate or correct** premises before they are passed to the LLM.  
   - Prevents factuality hallucinations from false assumptions.

2. **Faithfulness verification (after generation)**  
   - For each material claim in the generated output, retrieve supporting chunks.  
   - Check that the claim is **faithful** to the retrieved context (no unsupported extrapolation).  
   - Optionally use a lightweight NLI or “claim–evidence” model to score faithfulness.

### 3.2 RAG Pipeline Responsibilities

- **Ingestion**: Client data, benchmarks, playbooks, prior engagements (chunked, embedded, stored).
- **Retrieval**: Hybrid (keyword + vector) with metadata filters (client, industry, cost lever).
- **Citation**: Every agent response includes `source_chunks` and `premise_validation` in structured output.
- **Refusal**: If critical premises cannot be verified, the system returns “Unverifiable” and suggests human review instead of guessing.

### 3.3 Knowledge Base — Source of Truth

The **`/knowledge_base`** directory and the vector store (ChromaDB) form the **Source of Truth**. AI must search this data before answering to prevent hallucinations.

- **Layout**: `knowledge_base/benchmarks/` (PDFs, CSVs), `knowledge_base/contracts/` (contracts, tariffs).
- **Ingestion**: Backend ingests PDFs and CSVs via `POST /ingest/file`, `POST /ingest/path`, or `scripts/ingest_knowledge_base.py`.
- **Search-before-answer**: Use `scripts/search_knowledge.py` or `GET /verify/retrieve`; only answer from retrieved chunks.

### 3.4 Knowledge Base Contents

- Industry benchmarks (cost structures, KPIs) — in `knowledge_base/benchmarks/`.
- Contracts and commercial terms — in `knowledge_base/contracts/` (anonymize if needed).
- Internal playbooks and runbooks; prior engagement findings; public standards and regulations.

---

## 4. Backend (Python) — Agents & Services

### 4.1 Core Agents

| Agent | Role | Outcome link | RAG usage |
|-------|------|--------------|-----------|
| **Discovery** | Ingest client data (invoices, BOMs, usage), identify cost levers | List of levers + evidence | Retrieve similar engagements and benchmarks |
| **Quantification** | Size savings (€/year, %) per lever | Savings estimates with ranges | Ground numbers in benchmarks and formulas |
| **Recommendation** | Prioritized actions, implementation order | Action list with impact | Playbooks + prior cases |
| **Verification** | Check premises and claims against KB | Pass/fail + citations | Full RAG verification flow |
| **Runbook** | Turn approved recommendations into step-by-step execution | Runbook artifact | Templates + playbooks |

### 4.2 Stack

- **Runtime**: Python 3.11+
- **API**: FastAPI (async, OpenAPI).
- **Agents**: Structured LLM calls (e.g. with tool use / function calling); agent state in a small orchestration layer.
- **RAG**: Embeddings (e.g. OpenAI or open) + vector store (e.g. Chroma / Qdrant / pgvector); optional keyword index (e.g. Elasticsearch or SQL FTS).
- **Outcome tracking**: Store engagement goals, baseline, and realized savings; link findings to outcomes.

---

## 5. Dashboard (Next.js)

- **Engagements**: Create engagement, set scope (site, cost categories), attach data.
- **Findings**: View AI-generated findings with **citations** and verification status; approve/reject.
- **Cost levers**: Explore levers by category (energy, materials, labor, etc.) and impact.
- **Runbooks**: Approved recommendations rendered as executable runbooks.
- **Audit trail**: Who (human/agent) did what, when; which sources were used for each claim.

Tech: Next.js (App Router), React, TypeScript; API client to FastAPI; optional real-time (SSE or WebSocket) for long agent runs.

---

## 6. Outcome-Based Automation

- **Engagement**: Define target outcome (e.g. “Reduce energy cost by 10%” or “Identify €500k savings”).
- **Agents**: Propose only levers that are quantified and tied to that outcome.
- **Dashboard**: Show baseline vs. target vs. realized; link each finding to a lever and to a runbook step.
- **Iteration**: When new data arrives (e.g. post-implementation), re-run quantification and update realized outcome.

---

## 7. Security & Compliance

- **Data isolation**: Per-engagement or per-tenant indexing; no cross-client leakage in RAG.
- **PII**: No raw PII in vector store; anonymize or aggregate before embedding.
- **Audit**: All agent inputs/outputs and RAG retrievals logged for explainability and compliance.

---

## 8. Repository Layout (Target)

```
ConsultAI/
├── docs/                    # Architecture, runbooks, ADRs
├── backend/                 # Python agents + API + RAG
│   ├── agents/
│   ├── rag/
│   ├── api/
│   └── core/
├── dashboard/               # Next.js app
├── shared/                  # Types, contracts (optional)
└── scripts/                 # Ingestion, one-off jobs
```

This document is the single source of truth for the Obelisk architecture and RAG-first, outcome-based design. Implementation details live in code and in ADRs under `docs/`.
