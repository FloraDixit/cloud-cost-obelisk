"""
ConsultAI API: Obelisk backend. Outcome-based, RAG-verified.
"""
from __future__ import annotations

import tempfile
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from core.config import settings
from agents.discovery import DiscoveryAgent
from agents.verification import VerificationAgent
from agents.procurement import ProcurementAnalysisAgent, ProcurementAnalysisOutput
from agents.cloud_auditor import CloudCostAuditorAgent, CloudAuditorOutput
from core.cloud_audit_trail import (
    add_entries_from_run,
    get_audit_trail,
    get_entry,
    set_status,
    update_entry,
    get_command_center_summary,
)
from rag.retriever import RAGRetriever
from rag.ingest import ingest_file, ingest_directory


# ---------- Models ----------


class DiscoveryRequest(BaseModel):
    query: str = Field(..., description="Discovery question or scope")
    engagement_id: str | None = None
    industry: str | None = None
    cost_lever: str | None = None


class VerifyRequest(BaseModel):
    query: str = Field(..., description="Text or claim to verify")
    claims: list[str] | None = Field(None, description="Explicit claims to verify")
    engagement_id: str | None = None
    industry: str | None = None
    cost_lever: str | None = None


class Citation(BaseModel):
    chunk_id: str
    source: str
    content: str
    score: float


class AgentResponseModel(BaseModel):
    content: str
    source_chunks: list[dict[str, Any]]
    premise_validation: list[dict[str, Any]] | None = None
    verified: bool


# ---------- Lifespan ----------


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: ensure RAG store is reachable
    yield
    # Shutdown
    pass


# ---------- App ----------


app = FastAPI(
    title="ConsultAI API",
    description="Vertical AI-native industrial cost reduction — Obelisk model, RAG-first verification",
    version="0.1.0",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------- Routes ----------


@app.get("/health")
def health():
    return {"status": "ok", "model": "obelisk"}


@app.post("/agents/discovery", response_model=AgentResponseModel)
def discovery(req: DiscoveryRequest):
    """Run discovery agent: identify cost levers with RAG-grounded evidence."""
    agent = DiscoveryAgent()
    try:
        resp = agent.run(
            req.query,
            engagement_id=req.engagement_id,
            industry=req.industry,
            cost_lever=req.cost_lever,
        )
        return AgentResponseModel(
            content=resp.content,
            source_chunks=resp.source_chunks,
            premise_validation=resp.premise_validation,
            verified=resp.verified,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/agents/verify", response_model=AgentResponseModel)
def verify(req: VerifyRequest):
    """Verify claims against knowledge base. Prevents hallucinations."""
    agent = VerificationAgent()
    try:
        resp = agent.run(
            req.query,
            claims=req.claims,
            engagement_id=req.engagement_id,
            industry=req.industry,
            cost_lever=req.cost_lever,
        )
        return AgentResponseModel(
            content=resp.content,
            source_chunks=resp.source_chunks,
            premise_validation=resp.premise_validation,
            verified=resp.verified,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/verify/retrieve")
def verify_retrieve(q: str, top_k: int = 5, engagement_id: str | None = None):
    """Direct RAG retrieval for dashboard citation display."""
    retriever = RAGRetriever(top_k=top_k)
    chunks = retriever.retrieve(q, engagement_id=engagement_id)
    return {
        "query": q,
        "chunks": [
            {"chunk_id": c.chunk_id, "source": c.source, "content": c.content, "score": c.score}
            for c in chunks
        ],
    }


# ---------- Procurement Analysis Agent ----------


@app.post("/agents/procurement/analyze", response_model=ProcurementAnalysisOutput)
async def procurement_analyze(
    file: UploadFile = File(..., description="Client spending CSV"),
    industry: str | None = None,
    engagement_id: str | None = None,
    waste_threshold_pct: float = 10.0,
):
    """
    Autonomous Procurement Analysis: Plan → Search → Reason → Self-Correct → Output.
    Upload a client spending CSV; agent retrieves benchmarks from knowledge_base,
    identifies line items with over threshold waste, verifies with inference-time search,
    returns JSON of savings with citations to data sources.
    """
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Upload a CSV file (client spending)")
    try:
        contents = await file.read()
        agent = ProcurementAnalysisAgent()
        result = agent.run(
            csv_content=contents,
            engagement_id=engagement_id,
            industry=industry,
            waste_threshold=(waste_threshold_pct / 100.0),
        )
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ---------- Cloud Cost Auditor Agent ----------


@app.post("/agents/cloud-auditor/analyze", response_model=CloudAuditorOutput)
async def cloud_auditor_analyze(
    aws_cur: UploadFile = File(None),
    azure_consumption: UploadFile = File(None),
    gcp_billing_csv: UploadFile = File(None),
    gcp_billing_json: UploadFile = File(None),
):
    """
    Cloud Cost Auditor: Ingest multi-cloud data (AWS CUR, Azure Consumption, GCP Billing),
    identify drains (zombie EBS, over-provisioned RDS, S3 tier), benchmark RI vs Savings Plan vs Spot,
    return recommendations with reasoning.
    """
    agent = CloudCostAuditorAgent()
    aws_csv = None
    azure_json = None
    gcp_csv = None
    gcp_json = None
    if aws_cur and aws_cur.filename:
        aws_csv = await aws_cur.read()
    if azure_consumption and azure_consumption.filename:
        azure_json = await azure_consumption.read()
    if gcp_billing_csv and gcp_billing_csv.filename:
        gcp_csv = await gcp_billing_csv.read()
    if gcp_billing_json and gcp_billing_json.filename:
        gcp_json = await gcp_billing_json.read()
    if not any([aws_csv, azure_json, gcp_csv, gcp_json]):
        raise HTTPException(
            status_code=400,
            detail="Provide at least one file: aws_cur (CSV), azure_consumption (JSON), or gcp_billing (CSV/JSON)",
        )
    try:
        result = agent.run(
            aws_cur_csv=aws_csv,
            azure_consumption_json=azure_json,
            gcp_billing_csv=gcp_csv,
            gcp_billing_json=gcp_json,
        )
        add_entries_from_run(
            run_id=result.run_id,
            drains=result.drains,
            commitment_recommendations=result.commitment_recommendations,
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/agents/cloud-auditor/audit-trail")
def cloud_auditor_audit_trail(limit: int = 100, run_id: str | None = None, status: str | None = None):
    """Audit trail for Cloud Cost Auditor. Safe Execution: commands are only approved after human Approve."""
    return {"entries": get_audit_trail(limit=limit, run_id=run_id, status=status)}


class CloudAuditorApproveRequest(BaseModel):
    approved_by: str | None = Field(None, description="Identifier of approver (e.g. user id)")


@app.post("/agents/cloud-auditor/audit/{entry_id}/approve")
def cloud_auditor_approve(entry_id: str, body: CloudAuditorApproveRequest | None = None):
    """Human-in-the-Loop: Approve this recommendation. Command is then safe to execute (by human) outside this system."""
    if not get_entry(entry_id):
        raise HTTPException(status_code=404, detail="Entry not found")
    set_status(entry_id, "approved", approved_by=body.approved_by if body else None)
    return {"id": entry_id, "status": "approved", "message": "Approved. You may now execute the suggested command."}


@app.post("/agents/cloud-auditor/audit/{entry_id}/reject")
def cloud_auditor_reject(entry_id: str):
    """Reject this recommendation. Command will not be executed."""
    if not get_entry(entry_id):
        raise HTTPException(status_code=404, detail="Entry not found")
    set_status(entry_id, "rejected")
    return {"id": entry_id, "status": "rejected"}


class CloudAuditorModifyRequest(BaseModel):
    suggested_action: str | None = Field(None, description="Updated human-readable action")
    suggested_command: str | None = Field(None, description="Updated Terraform/CLI snippet")


@app.patch("/agents/cloud-auditor/audit/{entry_id}/modify")
def cloud_auditor_modify(entry_id: str, body: CloudAuditorModifyRequest):
    """Modify suggested action or command before approving."""
    if not get_entry(entry_id):
        raise HTTPException(status_code=404, detail="Entry not found")
    update_entry(entry_id, suggested_action=body.suggested_action, suggested_command=body.suggested_command)
    return {"id": entry_id, "message": "Updated. Approve when ready to execute."}


@app.get("/agents/cloud-auditor/command-center-summary")
def cloud_command_center_summary():
    """Cloud Savings Command Center: total annualized savings identified vs approved, pending count, strategic items."""
    return get_command_center_summary()


# ---------- Knowledge Base Ingestion (Source of Truth) ----------


def _knowledge_base_path() -> Path:
    """Resolve path to knowledge_base directory."""
    if settings.knowledge_base_dir:
        return Path(settings.knowledge_base_dir)
    # Default: sibling of backend (repo root) / knowledge_base
    backend_dir = Path(__file__).resolve().parent.parent
    return backend_dir.parent / "knowledge_base"


@app.post("/ingest/file")
async def ingest_upload(
    file: UploadFile = File(...),
    source_label: str | None = None,
    doc_type: str | None = None,
):
    """Upload a PDF or CSV and ingest into the vector store (Source of Truth)."""
    suf = Path(file.filename or "").suffix.lower()
    if suf not in (".pdf", ".csv"):
        raise HTTPException(status_code=400, detail="Only PDF and CSV are supported")
    try:
        contents = await file.read()
        with tempfile.NamedTemporaryFile(delete=False, suffix=suf) as tmp:
            tmp.write(contents)
            tmp_path = Path(tmp.name)
        try:
            result = ingest_file(
                tmp_path,
                source_label=source_label or file.filename,
                doc_type=doc_type or suf[1:],
            )
            return result
        finally:
            tmp_path.unlink(missing_ok=True)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


class IngestPathRequest(BaseModel):
    path: str = Field(..., description="Path relative to knowledge_base, e.g. benchmarks or benchmarks/file.csv")
    recursive: bool = Field(True, description="If path is a directory, ingest all PDFs/CSVs inside")


@app.post("/ingest/path")
def ingest_from_path(req: IngestPathRequest):
    """Ingest file(s) from the knowledge_base directory by relative path."""
    kb = _knowledge_base_path()
    if not kb.is_dir():
        raise HTTPException(status_code=500, detail=f"Knowledge base not found: {kb}")
    target = (kb / req.path.strip().lstrip("/")).resolve()
    if not str(target).startswith(str(kb.resolve())):
        raise HTTPException(status_code=400, detail="Path must be inside knowledge_base")
    if target.is_file():
        result = ingest_file(target)
        return {"results": [result]}
    if target.is_dir():
        results = ingest_directory(target, recursive=req.recursive)
        return {"results": results}
    raise HTTPException(status_code=404, detail="File or directory not found")


@app.get("/ingest/status")
def ingest_status():
    """Return knowledge_base path and availability."""
    kb = _knowledge_base_path()
    return {"knowledge_base_path": str(kb), "exists": kb.is_dir()}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "api.main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=True,
    )
