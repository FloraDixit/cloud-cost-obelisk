"use client";

import { useState, useEffect, useCallback } from "react";
import {
  Cloud,
  Server,
  Database,
  CheckCircle2,
  Pencil,
  XCircle,
  Cpu,
  HardDrive,
} from "lucide-react";

type Summary = {
  total_annualized_savings_identified: number;
  savings_approved_by_human: number;
  pending_count: number;
  strategic_items: string[];
  cloud_breakdown?: { aws: number; azure: number; gcp: number };
};

type AuditEntry = {
  id: string;
  run_id: string;
  recommendation_type: string;
  recommendation_key?: string;
  resource_description: string;
  suggested_action: string;
  suggested_command: string;
  confidence_pct: number;
  pricing_verified: boolean;
  status: string;
  annualized_savings?: number;
  compliance?: string[];
  created_at: string;
};

function formatCurrency(n: number) {
  if (n >= 1_000_000) return `$${(n / 1_000_000).toFixed(1)}M`;
  if (n >= 1_000) return `$${(n / 1_000).toFixed(1)}k`;
  return `$${n.toFixed(0)}`;
}

function resourceLabel(entry: AuditEntry): string {
  const key = entry.recommendation_key || "";
  if (key.includes("vol-") || entry.resource_description?.toLowerCase().includes("ebs")) {
    const vol = key.split(":")[1] || key;
    return `EBS Volume ${vol.slice(0, 14)}${vol.length > 14 ? "…" : ""}`;
  }
  if (key.includes("RDS") || entry.resource_description?.toLowerCase().includes("rds")) {
    return "RDS instance(s)";
  }
  if (key.includes("S3") || entry.resource_description?.toLowerCase().includes("s3")) {
    return "S3 Standard bucket(s)";
  }
  if (key.includes("EC2")) return "EC2 on-demand usage";
  if (key.includes("azure")) return "Azure consumption";
  if (key.includes("gcp")) return "GCP billing";
  return entry.resource_description || entry.suggested_action?.slice(0, 50) || "Resource";
}

export default function CommandCenterPage() {
  const [summary, setSummary] = useState<Summary | null>(null);
  const [pending, setPending] = useState<AuditEntry[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [modifyId, setModifyId] = useState<string | null>(null);
  const [modifyAction, setModifyAction] = useState("");
  const [modifyCommand, setModifyCommand] = useState("");

  const fetchData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [sumRes, trailRes] = await Promise.all([
        fetch("/api/backend/agents/cloud-auditor/command-center-summary"),
        fetch("/api/backend/agents/cloud-auditor/audit-trail?status=pending&limit=50"),
      ]);
      if (!sumRes.ok) throw new Error(await sumRes.text());
      if (!trailRes.ok) throw new Error(await trailRes.text());
      const sumData = await sumRes.json();
      const trailData = await trailRes.json();
      setSummary(sumData);
      setPending((trailData.entries || []).filter((e: AuditEntry) => e.status === "pending"));
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  const approve = async (entryId: string) => {
    try {
      const res = await fetch(`/api/backend/agents/cloud-auditor/audit/${entryId}/approve`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ approved_by: "command-center" }),
      });
      if (!res.ok) throw new Error(await res.text());
      await fetchData();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Approve failed");
    }
  };

  const reject = async (entryId: string) => {
    try {
      const res = await fetch(`/api/backend/agents/cloud-auditor/audit/${entryId}/reject`, { method: "POST" });
      if (!res.ok) throw new Error(await res.text());
      await fetchData();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Reject failed");
    }
  };

  const openModify = (e: AuditEntry) => {
    setModifyId(e.id);
    setModifyAction(e.suggested_action || "");
    setModifyCommand(e.suggested_command || "");
  };

  const saveModify = async () => {
    if (!modifyId) return;
    try {
      const res = await fetch(`/api/backend/agents/cloud-auditor/audit/${modifyId}/modify`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ suggested_action: modifyAction || undefined, suggested_command: modifyCommand || undefined }),
      });
      if (!res.ok) throw new Error(await res.text());
      setModifyId(null);
      await fetchData();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Update failed");
    }
  };

  const breakdown = summary?.cloud_breakdown ?? { aws: 0, azure: 0, gcp: 0 };
  const wedgeTotal = breakdown.aws + breakdown.azure + breakdown.gcp || 1;
  const wedgePct = (v: number) => (v / wedgeTotal) * 100;

  return (
    <div className="min-h-full bg-white text-navy font-sans">
      <div className="p-10 lg:p-14">
        {/* Savings Overview header — large bold numbers */}
        <header className="mb-14">
          <h1 className="text-xs font-bold uppercase tracking-[0.2em] text-slate-500 mb-3">
            Savings Overview
          </h1>
          <div className="flex flex-wrap items-baseline gap-8 gap-y-3">
            <span className="text-5xl lg:text-6xl font-bold text-navy tabular-nums tracking-tight">
              {loading ? "—" : summary ? formatCurrency(summary.total_annualized_savings_identified) : "$0"}
            </span>
            <span className="text-xl lg:text-2xl text-slate-500 font-medium">
              Annualized Savings Found
            </span>
          </div>
          <div className="flex items-center gap-3 mt-6">
            <div className="flex items-center gap-2 text-emerald-600">
              <CheckCircle2 className="h-5 w-5" />
              <span className="font-semibold tabular-nums text-navy">
                {summary ? formatCurrency(summary.savings_approved_by_human) : "$0"}
              </span>
              <span className="text-slate-500 text-sm">approved by human</span>
            </div>
          </div>
        </header>

        {error && (
          <div className="mb-10 rounded-2xl bg-red-50 border border-red-200 text-red-700 text-sm p-4">
            {error}
          </div>
        )}

        {/* Vertical Wedge — Multi-Cloud Leakage (AWS vs Azure vs GCP) */}
        <section className="mb-14">
          <h2 className="text-xs font-bold uppercase tracking-[0.2em] text-slate-500 mb-6">
            Multi-Cloud Leakage
          </h2>
          <div className="flex gap-2 items-end h-36 max-w-xl">
            <div
              className="flex-1 flex flex-col items-center justify-end gap-2 rounded-t rounded-b-sm border border-slate-200 bg-white min-w-[80px] overflow-hidden"
              title={`AWS ${formatCurrency(breakdown.aws)}`}
            >
              <div
                className="w-full rounded-t bg-amber-500/80 transition-all duration-300"
                style={{ height: `${wedgePct(breakdown.aws)}%`, minHeight: breakdown.aws ? "8px" : 0 }}
              />
              <div className="flex items-center gap-1.5 text-amber-700 pb-1.5">
                <Cloud className="h-4 w-4" />
                <span className="text-xs font-semibold text-navy">AWS</span>
              </div>
              <span className="text-[10px] text-slate-500 tabular-nums pb-1">{formatCurrency(breakdown.aws)}</span>
            </div>
            <div
              className="flex-1 flex flex-col items-center justify-end gap-2 rounded-t rounded-b-sm border border-slate-200 bg-white min-w-[80px] overflow-hidden"
              title={`Azure ${formatCurrency(breakdown.azure)}`}
            >
              <div
                className="w-full rounded-t bg-blue-500/80 transition-all duration-300"
                style={{ height: `${wedgePct(breakdown.azure)}%`, minHeight: breakdown.azure ? "8px" : 0 }}
              />
              <div className="flex items-center gap-1.5 text-blue-700 pb-1.5">
                <Server className="h-4 w-4" />
                <span className="text-xs font-semibold text-navy">Azure</span>
              </div>
              <span className="text-[10px] text-slate-500 tabular-nums pb-1">{formatCurrency(breakdown.azure)}</span>
            </div>
            <div
              className="flex-1 flex flex-col items-center justify-end gap-2 rounded-t rounded-b-sm border border-slate-200 bg-white min-w-[80px] overflow-hidden"
              title={`GCP ${formatCurrency(breakdown.gcp)}`}
            >
              <div
                className="w-full rounded-t bg-red-500/80 transition-all duration-300"
                style={{ height: `${wedgePct(breakdown.gcp)}%`, minHeight: breakdown.gcp ? "8px" : 0 }}
              />
              <div className="flex items-center gap-1.5 text-red-700 pb-1.5">
                <Database className="h-4 w-4" />
                <span className="text-xs font-semibold text-navy">GCP</span>
              </div>
              <span className="text-[10px] text-slate-500 tabular-nums pb-1">{formatCurrency(breakdown.gcp)}</span>
            </div>
          </div>
        </section>

        {/* Vertical Specialization */}
        <section className="mb-14">
          <h2 className="text-xs font-bold uppercase tracking-[0.2em] text-slate-500 mb-6">
            Vertical Specialization
          </h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6 max-w-2xl">
            <div className="rounded-2xl border border-slate-200 bg-white p-6">
              <div className="flex items-start gap-4">
                <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg border border-slate-200 text-slate-600">
                  <Cpu className="h-5 w-5" strokeWidth={1.5} />
                </div>
                <div className="min-w-0 flex-1">
                  <h3 className="text-sm font-semibold text-navy tracking-wide">
                    Compute Efficiency
                  </h3>
                  <p className="mt-1 text-xs text-slate-500 leading-relaxed">
                    EC2 on-demand utilization, right-sizing, and Reserved Instance coverage.
                  </p>
                  <p className="mt-3 text-sm text-slate-400 tabular-nums">
                    —
                  </p>
                </div>
              </div>
            </div>
            <div className="rounded-2xl border border-slate-200 bg-white p-6">
              <div className="flex items-start gap-4">
                <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg border border-slate-200 text-slate-600">
                  <HardDrive className="h-5 w-5" strokeWidth={1.5} />
                </div>
                <div className="min-w-0 flex-1">
                  <h3 className="text-sm font-semibold text-navy tracking-wide">
                    Storage Optimization
                  </h3>
                  <p className="mt-1 text-xs text-slate-500 leading-relaxed">
                    EBS volume provisioning, S3 tier analysis, and lifecycle recommendations.
                  </p>
                  <p className="mt-3 text-sm text-slate-400 tabular-nums">
                    —
                  </p>
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* Strategy Table */}
        <section>
          <h2 className="text-xs font-bold uppercase tracking-[0.2em] text-slate-500 mb-6">
            Strategy Table
          </h2>
          <div className="rounded-2xl border border-slate-200 bg-white overflow-hidden">
            <table className="w-full text-left">
              <thead>
                <tr className="border-b border-slate-200 bg-slate-50/80">
                  <th className="px-8 py-5 text-xs font-bold uppercase tracking-[0.15em] text-slate-500">
                    Resource
                  </th>
                  <th className="px-8 py-5 text-xs font-bold uppercase tracking-[0.15em] text-slate-500">
                    Identified waste
                  </th>
                  <th className="px-8 py-5 text-xs font-bold uppercase tracking-[0.15em] text-slate-500 w-48 text-right">
                    Action
                  </th>
                </tr>
              </thead>
              <tbody>
                {loading ? (
                  <tr>
                    <td colSpan={3} className="px-8 py-16 text-center text-slate-500">
                      Loading…
                    </td>
                  </tr>
                ) : pending.length === 0 ? (
                  <tr>
                    <td colSpan={3} className="px-8 py-16 text-center text-slate-500">
                      No pending recommendations. Run a Cloud Cost Auditor analysis to see resources here.
                    </td>
                  </tr>
                ) : (
                  pending.map((entry) => (
                    <tr
                      key={entry.id}
                      className="border-b border-slate-200 hover:bg-slate-50/60 transition-colors"
                    >
                      {modifyId === entry.id ? (
                        <td colSpan={3} className="px-8 py-6 bg-slate-50/80">
                          <div className="space-y-4">
                            <input
                              value={modifyAction}
                              onChange={(e) => setModifyAction(e.target.value)}
                              placeholder="Suggested action"
                              className="w-full rounded-xl border border-slate-200 bg-white px-4 py-2.5 text-navy text-sm placeholder:text-slate-400 focus:outline-none focus:ring-1 focus:ring-navy focus:border-navy"
                            />
                            <textarea
                              value={modifyCommand}
                              onChange={(e) => setModifyCommand(e.target.value)}
                              rows={3}
                              placeholder="Terraform / CLI"
                              className="w-full rounded-xl border border-slate-200 bg-white px-4 py-2.5 text-navy text-sm font-mono placeholder:text-slate-400 focus:outline-none focus:ring-1 focus:ring-navy focus:border-navy"
                            />
                            <div className="flex gap-3">
                              <button
                                onClick={saveModify}
                                className="px-5 py-2.5 rounded-xl text-sm font-semibold bg-navy text-white hover:bg-navy-light transition-colors"
                              >
                                Save & close
                              </button>
                              <button
                                onClick={() => setModifyId(null)}
                                className="px-5 py-2.5 rounded-xl text-sm font-medium border border-slate-200 text-slate-600 hover:bg-slate-100 transition-colors"
                              >
                                Cancel
                              </button>
                            </div>
                          </div>
                        </td>
                      ) : (
                        <>
                          <td className="px-8 py-5">
                            <div className="flex items-center gap-2">
                              <span className="font-medium text-navy">
                                {resourceLabel(entry)}
                              </span>
                              {entry.compliance && entry.compliance.length > 0 && (
                                <span className="inline-flex items-center gap-1 text-[10px] text-slate-500">
                                  {entry.compliance.map((c) => (
                                    <span
                                      key={c}
                                      className="px-1.5 py-0.5 rounded bg-slate-100 text-slate-500 border border-slate-200"
                                    >
                                      {c}
                                    </span>
                                  ))}
                                </span>
                              )}
                            </div>
                            <p className="text-slate-500 text-xs mt-1 truncate max-w-md">
                              {entry.suggested_action}
                            </p>
                          </td>
                          <td className="px-8 py-5">
                            <span className="text-emerald-600 font-semibold tabular-nums">
                              {entry.annualized_savings != null && entry.annualized_savings > 0
                                ? `${formatCurrency(entry.annualized_savings)}/yr`
                                : "—"}
                            </span>
                          </td>
                          <td className="px-8 py-5 text-right">
                            <div className="flex items-center justify-end gap-3">
                              <button
                                onClick={() => approve(entry.id)}
                                className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl text-sm font-semibold bg-navy text-white hover:bg-navy-light transition-colors"
                              >
                                <CheckCircle2 className="h-4 w-4" />
                                Approve Automation
                              </button>
                              <button
                                onClick={() => openModify(entry)}
                                className="p-2.5 rounded-xl text-slate-500 hover:bg-slate-100 hover:text-navy transition-colors"
                                title="Modify"
                              >
                                <Pencil className="h-4 w-4" />
                              </button>
                              <button
                                onClick={() => reject(entry.id)}
                                className="p-2.5 rounded-xl text-slate-500 hover:bg-red-50 hover:text-red-600 transition-colors"
                                title="Reject"
                              >
                                <XCircle className="h-4 w-4" />
                              </button>
                            </div>
                          </td>
                        </>
                      )}
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </section>
      </div>
    </div>
  );
}
