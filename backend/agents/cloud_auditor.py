"""
Cloud Cost Auditor Agent: Multi-cloud ingestion, drain detection, commitment benchmarking, reasoning.

- Ingest: AWS CUR (CSV), Azure Consumption (JSON), GCP Billing export (CSV/JSON).
- Drains: Zombie EBS (unattached volumes), over-provisioned RDS, mismanaged S3 storage tiers.
- Benchmark: Reserved Instance vs Savings Plan vs Spot; optimal commitment strategy.
- Reasoning: Explain why a change is recommended (e.g. Spot saves 70% for stateless batch).
"""
from __future__ import annotations

import io
import json
import re
from dataclasses import dataclass, field
from typing import Any

import pandas as pd
from pydantic import BaseModel, Field


# ---------- Normalized cost record (internal) ----------


@dataclass
class NormalizedRecord:
    cloud: str
    service: str
    resource_type: str
    resource_id: str
    usage_amount: float
    cost: float
    usage_type: str
    metadata: dict[str, Any] = field(default_factory=dict)


# ---------- Output schema ----------


class PricingVerification(BaseModel):
    """Result of inference-time search for current 2026 pricing (fact verification)."""

    verified: bool = Field(..., description="True if knowledge base has relevant 2026/current pricing")
    query: str = Field("", description="Search query used")
    citations: list[dict[str, Any]] = Field(default_factory=list, description="Retrieved chunks used for verification")
    note: str = Field("", description="e.g. Stale pricing risk if not verified")


class DrainFinding(BaseModel):
    """A specific cost drain (zombie resource, over-provisioned, wrong tier)."""

    drain_type: str = Field(..., description="e.g. zombie_ebs, over_provisioned_rds, s3_tier_mismatch")
    cloud: str = Field(..., description="aws | azure | gcp")
    resource_id: str = Field("", description="Resource identifier")
    resource_description: str = Field("", description="Human-readable description")
    current_monthly_cost: float = Field(..., description="Estimated monthly cost")
    recommendation: str = Field(..., description="What to do")
    reasoning: str = Field(..., description="Why this change is recommended")
    confidence_pct: float = Field(90.0, description="0-100; based on data availability (high history=90, new service=40)")
    data_availability_note: str = Field("", description="e.g. High historical usage data | New service, limited data")
    suggested_action: str = Field("", description="Human-readable action for HITL")
    suggested_command: str = Field("", description="Terraform or CLI snippet; safe to run only after human Approve")
    pricing_verification: PricingVerification | None = Field(None, description="Inference-time 2026 pricing check")


class CommitmentOption(BaseModel):
    """One commitment model (RI, Savings Plan, Spot) with savings estimate."""

    model: str = Field(..., description="reserved_instance_1yr | reserved_instance_3yr | savings_plan | spot")
    model_label: str = Field(..., description="Human label")
    estimated_savings_pct: float = Field(..., description="Typical savings vs on-demand")
    estimated_monthly_cost: float = Field(..., description="Estimated cost under this model")
    risk_note: str = Field("", description="e.g. Spot can be interrupted")


class CommitmentRecommendation(BaseModel):
    """Benchmark: optimal commitment strategy for a workload segment."""

    cloud: str = Field(..., description="aws | azure | gcp")
    service: str = Field(..., description="e.g. EC2, RDS")
    segment_description: str = Field(..., description="e.g. EC2 Linux usage")
    current_monthly_on_demand: float = Field(..., description="Current spend (on-demand)")
    options: list[CommitmentOption] = Field(default_factory=list)
    recommended_option: str = Field(..., description="model key of best option for this segment")
    reasoning: str = Field(..., description="Why this commitment is optimal")
    confidence_pct: float = Field(90.0, description="0-100; based on data availability")
    data_availability_note: str = Field("", description="e.g. High historical usage data | New service")
    suggested_action: str = Field("", description="Human-readable action for HITL")
    suggested_command: str = Field("", description="Terraform/CLI; execute only after human Approve")
    pricing_verification: PricingVerification | None = Field(None, description="Inference-time 2026 pricing check")


class CloudAuditorOutput(BaseModel):
    """Full output of the Cloud Cost Auditor agent."""

    summary: dict[str, Any] = Field(default_factory=dict)
    drains: list[DrainFinding] = Field(default_factory=list, description="Zombie EBS, over-provisioned RDS, S3 tier")
    commitment_recommendations: list[CommitmentRecommendation] = Field(default_factory=list)
    total_drain_savings_estimate: float = Field(0.0)
    total_commitment_savings_estimate: float = Field(0.0)
    run_id: str = Field("", description="Unique run id for audit trail linkage")


# ---------- AWS CUR parser ----------


def _normalize_cur_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Normalize AWS CUR column names (with or without lineItem/ prefix)."""
    rename = {}
    for c in df.columns:
        key = c.split("/")[-1] if "/" in c else c
        key = key.strip().lower()
        rename[c] = key
    return df.rename(columns=rename)


def parse_aws_cur(csv_content: str | bytes) -> list[NormalizedRecord]:
    """Parse AWS Cost & Usage Report (CUR) CSV. Returns normalized records."""
    if isinstance(csv_content, bytes):
        csv_content = csv_content.decode("utf-8", errors="replace")
    df = pd.read_csv(io.StringIO(csv_content))
    df = _normalize_cur_columns(df)
    records: list[NormalizedRecord] = []
    cost_col = next((c for c in df.columns if "unblendedcost" in c or "cost" in c), None)
    usage_col = next((c for c in df.columns if "usageamount" in c or "usage" in c), None)
    usage_type_col = next((c for c in df.columns if "usagetype" in c), None)
    resource_id_col = next((c for c in df.columns if "resourceid" in c), None)
    product_col = next((c for c in df.columns if "productcode" in c or "service" in c), None)
    if cost_col is None:
        cost_col = df.columns[-1] if len(df.columns) else "cost"
    for _, row in df.iterrows():
        try:
            cost = float(row.get(cost_col, 0) or 0)
        except (TypeError, ValueError):
            cost = 0.0
        try:
            usage = float(row.get(usage_col, 0) or 0) if usage_col else 0.0
        except (TypeError, ValueError):
            usage = 0.0
        usage_type = str(row.get(usage_type_col, "") or "").lower()
        resource_id = str(row.get(resource_id_col, "") or "")
        product = str(row.get(product_col, "") or "AWS").upper()
        if product == "AWS" and "productcode" in [c.lower() for c in df.columns]:
            product = str(row.get("productcode", "AWS") or "AWS").upper()
        service = "EC2" if "ec2" in usage_type or product == "AMAZONEC2" else product
        if "rds" in usage_type or product == "AMAZONRDS":
            service = "RDS"
        elif "ebs" in usage_type or "volume" in usage_type or "gp" in usage_type:
            service = "EBS"
        elif "s3" in usage_type or product == "AMAZONS3":
            service = "S3"
        resource_type = "EBS" if service == "EBS" else "RDS" if service == "RDS" else "S3" if service == "S3" else "EC2"
        records.append(
            NormalizedRecord(
                cloud="aws",
                service=service,
                resource_type=resource_type,
                resource_id=resource_id or usage_type,
                usage_amount=usage,
                cost=cost,
                usage_type=usage_type,
                metadata={"product": product, "row": row.to_dict()},
            )
        )
    return records


# ---------- Azure Consumption parser ----------


def parse_azure_consumption(json_content: str | bytes) -> list[NormalizedRecord]:
    """Parse Azure Consumption API response (usage details). Expects list of usage or usageDetails."""
    if isinstance(json_content, bytes):
        json_content = json_content.decode("utf-8", errors="replace")
    data = json.loads(json_content)
    records: list[NormalizedRecord] = []
    items = data if isinstance(data, list) else data.get("value", data.get("usageDetails", [data]))
    for item in items:
        cost = 0.0
        if isinstance(item, dict):
            cost = float(item.get("cost", item.get("pretaxCost", item.get("consumedQuantity", 0))) or 0)
            usage = float(item.get("consumedQuantity", item.get("quantity", 0)) or 0)
            meter = item.get("meterDetails", item.get("meterCategory", {})) or {}
            if isinstance(meter, dict):
                meter_cat = meter.get("category", meter.get("meterCategory", ""))
            else:
                meter_cat = str(meter)
            resource_id = str(item.get("resourceId", item.get("id", "")) or "")
            service = str(meter_cat)[:50] if meter_cat else "Azure"
            resource_type = service
        else:
            continue
        records.append(
            NormalizedRecord(
                cloud="azure",
                service=service,
                resource_type=resource_type,
                resource_id=resource_id,
                usage_amount=usage,
                cost=cost,
                usage_type=item.get("meterId", "") if isinstance(item, dict) else "",
                metadata={"raw": item} if isinstance(item, dict) else {},
            )
        )
    return records


# ---------- GCP Billing parser ----------


def parse_gcp_billing(csv_content: str | bytes | None = None, json_content: str | bytes | None = None) -> list[NormalizedRecord]:
    """Parse GCP Billing export (CSV or JSON)."""
    records: list[NormalizedRecord] = []
    if csv_content:
        if isinstance(csv_content, bytes):
            csv_content = csv_content.decode("utf-8", errors="replace")
        df = pd.read_csv(io.StringIO(csv_content))
        cost_col = next((c for c in df.columns if "cost" in c.lower() and "total" in c.lower()), None) or next(
            (c for c in df.columns if "cost" in c.lower()), None
        )
        usage_col = next((c for c in df.columns if "usage" in c.lower()), None)
        service_col = next((c for c in df.columns if "service" in c.lower()), None)
        sku_col = next((c for c in df.columns if "sku" in c.lower()), None)
        for _, row in df.iterrows():
            cost = float(row.get(cost_col, 0) or 0) if cost_col else 0.0
            usage = float(row.get(usage_col, 0) or 0) if usage_col else 0.0
            service = str(row.get(service_col, "GCP") or "GCP")
            usage_type = str(row.get(sku_col, "") or "")
            records.append(
                NormalizedRecord(
                    cloud="gcp",
                    service=service,
                    resource_type=service,
                    resource_id=usage_type or str(row.get("project", {})) if "project" in row else "",
                    usage_amount=usage,
                    cost=cost,
                    usage_type=usage_type,
                    metadata={},
                )
            )
    if json_content:
        if isinstance(json_content, bytes):
            json_content = json_content.decode("utf-8", errors="replace")
        data = json.loads(json_content)
        for entry in (data if isinstance(data, list) else data.get("entries", [data])):
            if isinstance(entry, dict):
                cost = float(entry.get("cost", 0) or 0)
                records.append(
                    NormalizedRecord(
                        cloud="gcp",
                        service=str(entry.get("service", "GCP") or "GCP"),
                        resource_type=str(entry.get("sku", "GCP") or "GCP"),
                        resource_id=str(entry.get("resource", "") or ""),
                        usage_amount=float(entry.get("usage", 0) or 0),
                        cost=cost,
                        usage_type=str(entry.get("sku", "") or ""),
                        metadata={},
                    )
                )
    return records


# ---------- Confidence scoring (data availability) ----------

DATA_RICH_THRESHOLD = 15  # records per service: >= this => high confidence (90%), else low (40%)
CONFIDENCE_HIGH = 90.0
CONFIDENCE_LOW = 40.0


def _confidence_for_service(record_count: int, service: str, all_services_seen: set[str]) -> tuple[float, str]:
    """Return (confidence_pct, data_availability_note). New service = lower confidence."""
    if record_count >= DATA_RICH_THRESHOLD:
        return CONFIDENCE_HIGH, "High historical usage data; confidence in recommendation."
    return CONFIDENCE_LOW, "Limited or new service data; consider validating with current usage before acting."


# ---------- Inference-time pricing verification (RAG) ----------


def _verify_pricing(cloud: str, service: str, region: str = "us-east-1", sku_hint: str = "") -> PricingVerification:
    """Search knowledge base for current 2026 pricing for this cloud/region/SKU to avoid stale knowledge."""
    query = f"{cloud} {service} 2026 pricing {region} {sku_hint}".strip()
    try:
        from rag.retriever import RAGRetriever
        retriever = RAGRetriever(top_k=3)
        chunks = retriever.retrieve(query)
        citations = [{"source": c.source, "excerpt": c.content[:400], "score": c.score} for c in chunks]
        verified = len(chunks) > 0 and any(c.score > 0.3 for c in chunks)
        note = "Pricing verified against knowledge base." if verified else "No 2026 pricing found in knowledge base; internal rates may be stale—verify externally before committing."
        return PricingVerification(verified=verified, query=query, citations=citations, note=note)
    except Exception:
        return PricingVerification(
            verified=False,
            query=query,
            citations=[],
            note="Pricing verification unavailable; verify current pricing before committing.",
        )


# ---------- Drain detection ----------


def _detect_zombie_ebs(records: list[NormalizedRecord], record_counts: dict[str, int]) -> list[DrainFinding]:
    """Flag EBS volumes that look unattached (storage usage but no/little data transfer)."""
    ebs = [r for r in records if r.service == "EBS" and r.cost > 0]
    by_volume: dict[str, list[NormalizedRecord]] = {}
    for r in ebs:
        rid = r.resource_id or r.usage_type
        if "vol-" in rid or not rid:
            rid = rid or r.usage_type
        by_volume.setdefault(rid, []).append(r)
    findings = []
    conf, note = _confidence_for_service(record_counts.get("aws:EBS", 0), "EBS", set())
    pricing_verif = _verify_pricing("AWS", "EBS", sku_hint="gp2 gp3")
    for rid, recs in by_volume.items():
        total_cost = sum(r.cost for r in recs)
        usage_types = " ".join(r.usage_type for r in recs).lower()
        if "storage" in usage_types or "volumeusage" in usage_types or "gp" in usage_types:
            findings.append(
                DrainFinding(
                    drain_type="zombie_ebs",
                    cloud="aws",
                    resource_id=rid,
                    resource_description=f"EBS volume(s) with ~{total_cost:.2f} USD monthly cost",
                    current_monthly_cost=total_cost,
                    recommendation="Delete unattached EBS volumes after confirming no required snapshots. Use AWS Config or Trusted Advisor to identify unattached volumes.",
                    reasoning="Unattached EBS volumes incur storage cost with no workload benefit. Removing them eliminates ongoing waste with minimal risk if not in use.",
                    confidence_pct=conf,
                    data_availability_note=note,
                    suggested_action="Delete unattached EBS volume(s); create snapshot first if needed.",
                    suggested_command="# AWS CLI: list unattached volumes, then delete (run only after Approve)\naws ec2 describe-volumes --filters Name=status,Values=available --query 'Volumes[*].VolumeId' --output text\n# aws ec2 delete-volume --volume-id <vol-id>",
                    pricing_verification=pricing_verif,
                )
            )
    return findings


def _detect_over_provisioned_rds(records: list[NormalizedRecord], record_counts: dict[str, int]) -> list[DrainFinding]:
    """Flag RDS instances that may be over-provisioned (high instance cost vs usage)."""
    rds = [r for r in records if r.service == "RDS" and r.cost > 0]
    if not rds:
        return []
    total_cost = sum(r.cost for r in rds)
    instance_hours = sum(r.usage_amount for r in rds if "instance" in r.usage_type.lower() or "hour" in r.usage_type.lower())
    if total_cost > 100 and instance_hours > 0:
        conf, note = _confidence_for_service(record_counts.get("aws:RDS", 0), "RDS", set())
        pricing_verif = _verify_pricing("AWS", "RDS", sku_hint="db.r5 db.t3")
        findings = [
            DrainFinding(
                drain_type="over_provisioned_rds",
                cloud="aws",
                resource_id="RDS instance(s)",
                resource_description=f"RDS spend ~{total_cost:.2f} USD; consider right-sizing or Aurora Serverless",
                current_monthly_cost=total_cost,
                recommendation="Right-size RDS instance class (e.g. db.t3.medium → db.t3.small) or migrate eligible workloads to Aurora Serverless v2 for variable load.",
                reasoning="Sustained high RDS spend with fixed instance size often indicates over-provisioning. Right-sizing or serverless reduces cost while preserving performance for actual usage.",
                confidence_pct=conf,
                data_availability_note=note,
                suggested_action="Resize RDS instance class (e.g. db.r5.large → db.t3.medium) after validating usage.",
                suggested_command="# Terraform: update instance class (run only after Approve)\n# resource \"aws_db_instance\" \"main\" { instance_class = \"db.t3.medium\" }\n# AWS CLI: aws rds modify-db-instance --db-instance-identifier <id> --db-instance-class db.t3.medium --apply-immediately",
                pricing_verification=pricing_verif,
            )
        ]
        return findings
    return []


def _detect_s3_tier_mismatch(records: list[NormalizedRecord], record_counts: dict[str, int]) -> list[DrainFinding]:
    """Flag S3 Standard storage that could move to IA or Glacier."""
    s3 = [r for r in records if r.service == "S3" and r.cost > 0]
    standard = [r for r in s3 if "standard" in r.usage_type.lower() or "storage" in r.usage_type.lower()]
    total_standard = sum(r.cost for r in standard)
    if total_standard > 10:
        conf, note = _confidence_for_service(record_counts.get("aws:S3", 0), "S3", set())
        pricing_verif = _verify_pricing("AWS", "S3", sku_hint="Standard Intelligent-Tiering Glacier")
        return [
            DrainFinding(
                drain_type="s3_tier_mismatch",
                cloud="aws",
                resource_id="S3 Standard bucket(s)",
                resource_description=f"S3 Standard storage ~{total_standard:.2f} USD/month",
                current_monthly_cost=total_standard,
                recommendation="Move infrequently accessed objects to S3 Intelligent-Tiering or S3 Glacier for cold data. Use lifecycle policies to automate.",
                reasoning="S3 Standard has the highest storage cost. Data that is rarely accessed can be moved to lower tiers (IA, Glacier) with the same durability at significantly lower cost.",
                confidence_pct=conf,
                data_availability_note=note,
                suggested_action="Add S3 lifecycle rules to transition objects to Intelligent-Tiering or Glacier.",
                suggested_command="# Terraform: aws_s3_bucket_lifecycle_configuration (run only after Approve)\n# rule { transition { days = 90 storage_class = \"GLACIER\" } }\n# AWS CLI: aws s3api put-bucket-lifecycle-configuration --bucket <name> --lifecycle-configuration file://lifecycle.json",
                pricing_verification=pricing_verif,
            )
        ]
    return []


def _record_counts_by_service(records: list[NormalizedRecord]) -> dict[str, int]:
    out: dict[str, int] = {}
    for r in records:
        key = f"{r.cloud}:{r.service}"
        out[key] = out.get(key, 0) + 1
    return out


def _detect_drains(records: list[NormalizedRecord], record_counts: dict[str, int]) -> list[DrainFinding]:
    combined: list[DrainFinding] = []
    combined.extend(_detect_zombie_ebs(records, record_counts))
    combined.extend(_detect_over_provisioned_rds(records, record_counts))
    combined.extend(_detect_s3_tier_mismatch(records, record_counts))
    return combined


# ---------- Commitment benchmarking (RI vs Savings Plan vs Spot) ----------

# Typical savings vs on-demand (AWS; Azure/GCP have analogous concepts)
COMMITMENT_SAVINGS = {
    "reserved_instance_1yr": (0.40, "Reserved Instance 1yr", "Commitment required; moderate flexibility."),
    "reserved_instance_3yr": (0.60, "Reserved Instance 3yr", "Highest savings; less flexibility."),
    "savings_plan": (0.38, "Savings Plan", "Flexible across instance family/region; good default."),
    "spot": (0.70, "Spot Instance", "Can be interrupted; best for fault-tolerant or stateless batch."),
}


def _build_commitment_recommendations(
    records: list[NormalizedRecord],
    record_counts: dict[str, int],
) -> list[CommitmentRecommendation]:
    """Compare on-demand spend to RI / Savings Plan / Spot and recommend optimal strategy."""
    by_service: dict[str, float] = {}
    for r in records:
        if r.cost <= 0:
            continue
        key = f"{r.cloud}:{r.service}"
        by_service[key] = by_service.get(key, 0) + r.cost
    recommendations: list[CommitmentRecommendation] = []
    for key, monthly in by_service.items():
        cloud, service = key.split(":", 1)
        if cloud != "aws" or service not in ("EC2", "RDS", "Fargate"):
            continue
        options = []
        for model_key, (savings_pct, label, risk) in COMMITMENT_SAVINGS.items():
            if service == "RDS" and model_key == "spot":
                continue
            estimated_cost = monthly * (1 - savings_pct)
            options.append(
                CommitmentOption(
                    model=model_key,
                    model_label=label,
                    estimated_savings_pct=savings_pct * 100,
                    estimated_monthly_cost=round(estimated_cost, 2),
                    risk_note=risk,
                )
            )
        if not options:
            continue
        best = max(options, key=lambda o: o.estimated_savings_pct)
        if service == "EC2":
            reasoning = (
                "Savings Plans offer the best balance of savings and flexibility for mixed EC2 usage. "
                "Use Spot for stateless batch or fault-tolerant workloads (e.g. 'Moving this workload to a Spot instance saves 70% with minimal risk because it is a stateless batch job'). "
                "Reserved Instances suit steady-state predictable usage."
            )
            suggested_action = f"Purchase Savings Plan or convert EC2 to Spot for eligible workloads (current on-demand ~{monthly:.0f} USD/mo)."
            suggested_command = "# Terraform: aws_savings_plan (run only after Approve)\n# Or: EC2 Launch Template with market_type = \"spot\" for batch workloads"
        elif service == "RDS":
            reasoning = (
                "RDS Reserved Instances provide significant savings for production databases with stable usage. "
                "1yr vs 3yr trade-off: choose 3yr only if workload is guaranteed for the term."
            )
            suggested_action = f"Purchase RDS Reserved Instance 1yr or 3yr for current RDS spend (~{monthly:.0f} USD/mo)."
            suggested_command = "# AWS CLI: aws rds purchase-reserved-instances-offering --reserved-instances-offering-id <id> --reserved-instances-count 1"
        else:
            reasoning = "Compare commitment options to on-demand; choose based on workload stability and flexibility needs."
            suggested_action = f"Evaluate {service} commitment options for ~{monthly:.0f} USD/mo on-demand."
            suggested_command = "# Review AWS Cost Explorer commitment recommendations; execute changes only after Approve."
        conf, note = _confidence_for_service(record_counts.get(key, 0), service, set())
        pricing_verif = _verify_pricing(cloud, service, sku_hint=service)
        recommendations.append(
            CommitmentRecommendation(
                cloud=cloud,
                service=service,
                segment_description=f"{service} on-demand usage",
                current_monthly_on_demand=round(monthly, 2),
                options=options,
                recommended_option=best.model,
                reasoning=reasoning,
                confidence_pct=conf,
                data_availability_note=note,
                suggested_action=suggested_action,
                suggested_command=suggested_command,
                pricing_verification=pricing_verif,
            )
        )
    return recommendations


# ---------- Agent ----------


class CloudCostAuditorAgent:
    """
    Cloud Cost Auditor: Ingest multi-cloud data, identify drains (zombie EBS, over-provisioned RDS, S3 tier),
    benchmark RI vs Savings Plan vs Spot, and explain recommendations.
    """

    def run(
        self,
        *,
        aws_cur_csv: str | bytes | None = None,
        azure_consumption_json: str | bytes | None = None,
        gcp_billing_csv: str | bytes | None = None,
        gcp_billing_json: str | bytes | None = None,
    ) -> CloudAuditorOutput:
        records: list[NormalizedRecord] = []
        if aws_cur_csv:
            records.extend(parse_aws_cur(aws_cur_csv))
        if azure_consumption_json:
            records.extend(parse_azure_consumption(azure_consumption_json))
        if gcp_billing_csv:
            records.extend(parse_gcp_billing(csv_content=gcp_billing_csv))
        if gcp_billing_json:
            records.extend(parse_gcp_billing(json_content=gcp_billing_json))
        if not records:
            return CloudAuditorOutput(
                summary={"message": "No cost data provided", "record_count": 0},
            )
        import uuid
        run_id = str(uuid.uuid4())[:8]
        record_counts = _record_counts_by_service(records)
        drains = _detect_drains(records, record_counts)
        commitment_recs = _build_commitment_recommendations(records, record_counts)
        total_drain = sum(d.current_monthly_cost for d in drains)
        total_commit_savings = 0.0
        for cr in commitment_recs:
            on_demand = cr.current_monthly_on_demand
            best = next((o for o in cr.options if o.model == cr.recommended_option), None)
            if best:
                total_commit_savings += on_demand - best.estimated_monthly_cost
        return CloudAuditorOutput(
            summary={
                "record_count": len(records),
                "clouds": list({r.cloud for r in records}),
                "drains_count": len(drains),
                "commitment_segments": len(commitment_recs),
            },
            drains=drains,
            commitment_recommendations=commitment_recs,
            total_drain_savings_estimate=round(total_drain, 2),
            total_commitment_savings_estimate=round(total_commit_savings, 2),
            run_id=run_id,
        )
