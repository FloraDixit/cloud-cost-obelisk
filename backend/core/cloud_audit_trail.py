"""
Audit trail for Cloud Cost Auditor: Safe Execution gate (HITL).
AI suggests actions and Terraform/CLI commands; execution is allowed only after human Approve.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

# In-memory store; optional file persistence
_entries: list[dict[str, Any]] = []
_AUDIT_FILE = Path("data/cloud_audit_trail.json")


def _load() -> None:
    global _entries
    if _entries:
        return
    if _AUDIT_FILE.exists():
        try:
            _entries = json.loads(_AUDIT_FILE.read_text())
        except Exception:
            _entries = []


def _save() -> None:
    _AUDIT_FILE.parent.mkdir(parents=True, exist_ok=True)
    _AUDIT_FILE.write_text(json.dumps(_entries, indent=2))


def _annualized_savings_drain(d: Any) -> float:
    """Drain: savings = current monthly cost eliminated (annualized)."""
    return (getattr(d, "current_monthly_cost", 0) or 0) * 12


def _annualized_savings_commitment(c: Any) -> float:
    """Commitment: savings = on_demand - recommended option cost, annualized."""
    on_demand = getattr(c, "current_monthly_on_demand", 0) or 0
    best = getattr(c, "recommended_option", None)
    options = getattr(c, "options", []) or []
    rec_cost = 0.0
    for o in options:
        if getattr(o, "model", None) == best:
            rec_cost = getattr(o, "estimated_monthly_cost", 0) or 0
            break
    return max(0, on_demand - rec_cost) * 12


def _compliance_drain(drain_type: str) -> list[str]:
    """Map drain type to compliance frameworks."""
    return ["FinOps Framework"]
    # Cost optimization aligns with FinOps; could add Well-Architected for specific types


def _compliance_commitment(service: str) -> list[str]:
    return ["FinOps Framework", "Well-Architected Review"]


def add_entries_from_run(
    run_id: str,
    drains: list[Any],
    commitment_recommendations: list[Any],
) -> list[str]:
    """Register all recommendations from a run as pending audit entries. Returns list of entry ids."""
    _load()
    ids = []
    for d in drains:
        eid = str(uuid4())[:12]
        pricing_verified = False
        if getattr(d, "pricing_verification", None):
            pricing_verified = getattr(d.pricing_verification, "verified", False)
        drain_type = getattr(d, "drain_type", "")
        _entries.append({
            "id": eid,
            "run_id": run_id,
            "recommendation_type": "drain",
            "recommendation_key": f"{drain_type}:{getattr(d, 'resource_id', '')}",
            "resource_description": getattr(d, "resource_description", ""),
            "suggested_action": getattr(d, "suggested_action", ""),
            "suggested_command": getattr(d, "suggested_command", ""),
            "confidence_pct": getattr(d, "confidence_pct", 0),
            "pricing_verified": pricing_verified,
            "status": "pending",
            "annualized_savings": _annualized_savings_drain(d),
            "compliance": _compliance_drain(drain_type),
            "created_at": datetime.now(tz=timezone.utc).isoformat(),
            "updated_at": datetime.now(tz=timezone.utc).isoformat(),
            "approved_by": None,
        })
        ids.append(eid)
    for c in commitment_recommendations:
        eid = str(uuid4())[:12]
        pricing_verified = False
        if getattr(c, "pricing_verification", None):
            pricing_verified = getattr(c.pricing_verification, "verified", False)
        service = getattr(c, "service", "")
        _entries.append({
            "id": eid,
            "run_id": run_id,
            "recommendation_type": "commitment",
            "recommendation_key": f"{getattr(c, 'cloud', '')}:{service}",
            "resource_description": getattr(c, "segment_description", ""),
            "suggested_action": getattr(c, "suggested_action", ""),
            "suggested_command": getattr(c, "suggested_command", ""),
            "confidence_pct": getattr(c, "confidence_pct", 0),
            "pricing_verified": pricing_verified,
            "status": "pending",
            "annualized_savings": _annualized_savings_commitment(c),
            "compliance": _compliance_commitment(service),
            "created_at": datetime.now(tz=timezone.utc).isoformat(),
            "updated_at": datetime.now(tz=timezone.utc).isoformat(),
            "approved_by": None,
        })
        ids.append(eid)
    _save()
    return ids


def get_audit_trail(limit: int = 100, run_id: str | None = None, status: str | None = None) -> list[dict[str, Any]]:
    """Return audit entries, optionally filtered by run_id or status."""
    _load()
    out = list(_entries)
    if run_id:
        out = [e for e in out if e.get("run_id") == run_id]
    if status:
        out = [e for e in out if e.get("status") == status]
    out.sort(key=lambda e: e.get("created_at", ""), reverse=True)
    return out[:limit]


def get_entry(entry_id: str) -> dict[str, Any] | None:
    _load()
    for e in _entries:
        if e.get("id") == entry_id:
            return e
    return None


def set_status(entry_id: str, status: str, approved_by: str | None = None) -> bool:
    """Set status to approved or rejected. Returns True if found and updated."""
    _load()
    for e in _entries:
        if e.get("id") == entry_id:
            e["status"] = status
            e["updated_at"] = datetime.now(tz=timezone.utc).isoformat()
            if approved_by:
                e["approved_by"] = approved_by
            _save()
            return True
    return False


def update_entry(
    entry_id: str,
    suggested_action: str | None = None,
    suggested_command: str | None = None,
) -> bool:
    """Modify suggested action or command. Returns True if found and updated."""
    _load()
    for e in _entries:
        if e.get("id") == entry_id:
            if suggested_action is not None:
                e["suggested_action"] = suggested_action
            if suggested_command is not None:
                e["suggested_command"] = suggested_command
            e["updated_at"] = datetime.now(tz=timezone.utc).isoformat()
            _save()
            return True
    return False


def _infer_cloud(entry: dict[str, Any]) -> str:
    """Infer cloud from recommendation_key or type. Returns aws | azure | gcp."""
    key = (entry.get("recommendation_key") or "").lower()
    if key.startswith("azure:"):
        return "azure"
    if key.startswith("gcp:"):
        return "gcp"
    if key.startswith("aws:") or entry.get("recommendation_type") == "drain":
        return "aws"
    return "aws"


def get_command_center_summary() -> dict[str, Any]:
    """Aggregates for Cloud Savings Command Center: total identified, approved, pending, strategic items, cloud breakdown."""
    _load()
    total_identified = sum(e.get("annualized_savings") or 0 for e in _entries)
    savings_approved = sum(
        (e.get("annualized_savings") or 0) for e in _entries if e.get("status") == "approved"
    )
    pending = [e for e in _entries if e.get("status") == "pending"]
    cloud_breakdown: dict[str, float] = {"aws": 0, "azure": 0, "gcp": 0}
    for e in _entries:
        cloud = _infer_cloud(e)
        cloud_breakdown[cloud] = cloud_breakdown.get(cloud, 0) + (e.get("annualized_savings") or 0)
    # Strategic / Obelisk: high-level architecture items (static + from commitments/drains)
    strategic = [
        "Consolidate 12 small accounts into 1 Organizational Unit (OU) for centralized billing and governance.",
        "Standardize on a single region for non-latency workloads to reduce data transfer and support costs.",
        "Enable Cost Explorer and Budgets at the organization level for FinOps visibility.",
    ]
    for e in _entries:
        desc = (e.get("resource_description") or "").strip()
        action = (e.get("suggested_action") or "").strip()
        if not desc and not action:
            continue
        savings = e.get("annualized_savings") or 0
        if e.get("recommendation_type") == "commitment" and savings > 0:
            strategic.append(f"Purchase {e.get('recommendation_key', '').replace(':', ' ')} commitment — ${savings/1000:.1f}k/year potential.")
        if e.get("recommendation_type") == "drain" and "EBS" in (e.get("recommendation_key") or ""):
            strategic.append("Remove unattached EBS volumes and snapshots to eliminate waste (FinOps cost optimization).")
    return {
        "total_annualized_savings_identified": round(total_identified, 2),
        "savings_approved_by_human": round(savings_approved, 2),
        "pending_count": len(pending),
        "strategic_items": strategic[:15],
        "cloud_breakdown": { k: round(v, 2) for k, v in cloud_breakdown.items() },
    }
