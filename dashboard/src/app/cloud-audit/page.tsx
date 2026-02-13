"use client";

import { useState, useEffect, useCallback } from "react";

type AuditEntry = {
  id: string;
  run_id: string;
  recommendation_type: string;
  recommendation_key: string;
  resource_description: string;
  suggested_action: string;
  suggested_command: string;
  confidence_pct: number;
  pricing_verified: boolean;
  status: string;
  created_at: string;
  updated_at: string;
  approved_by: string | null;
};

export default function CloudAuditPage() {
  const [entries, setEntries] = useState<AuditEntry[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [expandedId, setExpandedId] = useState<string | null>(null);

  const fetchTrail = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetch("/api/backend/agents/cloud-auditor/audit-trail?limit=50");
      if (!res.ok) throw new Error(await res.text());
      const data = await res.json();
      setEntries(data.entries || []);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load audit trail");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchTrail();
  }, [fetchTrail]);

  const approve = async (entryId: string) => {
    try {
      const res = await fetch(`/api/backend/agents/cloud-auditor/audit/${entryId}/approve`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ approved_by: "dashboard" }),
      });
      if (!res.ok) throw new Error(await res.text());
      await fetchTrail();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Approve failed");
    }
  };

  const reject = async (entryId: string) => {
    try {
      const res = await fetch(`/api/backend/agents/cloud-auditor/audit/${entryId}/reject`, {
        method: "POST",
      });
      if (!res.ok) throw new Error(await res.text());
      await fetchTrail();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Reject failed");
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">Cloud Cost Auditor — Audit Trail & Safe Execution</h1>
        <p className="text-obelisk-muted mt-1">
          Human-in-the-Loop: AI suggests actions and Terraform/CLI commands. Commands must not be executed until you click Approve.
        </p>
      </div>

      <div className="rounded-xl border border-amber-700/50 bg-amber-950/20 px-4 py-3 text-sm text-amber-200">
        <strong>Safe Execution gate:</strong> The AI can suggest an action (e.g. resize instance), but it cannot execute the Terraform or CLI command without a human clicking Approve below. After approval, you may run the suggested command in your own environment.
      </div>

      {error && (
        <div className="rounded-lg bg-red-900/20 border border-red-800 text-red-300 text-sm p-3">
          {error}
        </div>
      )}

      {loading ? (
        <p className="text-slate-400">Loading audit trail…</p>
      ) : entries.length === 0 ? (
        <div className="p-8 rounded-xl bg-obelisk-slate border border-slate-700/50 text-center text-slate-500">
          No audit entries yet. Run a Cloud Cost Auditor analysis to see recommendations here.
        </div>
      ) : (
        <div className="space-y-4">
          {entries.map((entry) => (
            <div
              key={entry.id}
              className="rounded-xl bg-obelisk-slate border border-slate-700/50 overflow-hidden"
            >
              <div className="px-6 py-4 flex flex-wrap items-center gap-3">
                <span className="text-slate-200 font-medium">{entry.resource_description || entry.recommendation_key}</span>
                <span className={`text-xs font-medium px-2 py-1 rounded ${
                  entry.status === "approved" ? "bg-emerald-900/50 text-emerald-300" :
                  entry.status === "rejected" ? "bg-red-900/40 text-red-300" :
                  "bg-slate-600 text-slate-300"
                }`}>
                  {entry.status}
                </span>
                <span className="text-slate-400 text-sm">
                  Confidence: <span className={entry.confidence_pct >= 85 ? "text-emerald-400" : "text-amber-400"}>{entry.confidence_pct}%</span>
                </span>
                <span className="text-slate-400 text-sm">
                  Pricing verified: {entry.pricing_verified ? (
                    <span className="text-emerald-400">Yes</span>
                  ) : (
                    <span className="text-amber-400">No — verify 2026 pricing externally</span>
                  )}
                </span>
                <span className="text-slate-500 text-xs">Run: {entry.run_id}</span>
                {entry.status === "pending" && (
                  <div className="flex gap-2 ml-auto">
                    <button
                      onClick={() => approve(entry.id)}
                      className="px-3 py-1.5 rounded text-sm font-medium bg-emerald-600/80 text-white hover:bg-emerald-600"
                    >
                      Approve
                    </button>
                    <button
                      onClick={() => reject(entry.id)}
                      className="px-3 py-1.5 rounded text-sm font-medium bg-red-900/60 text-red-200 hover:bg-red-800/60"
                    >
                      Reject
                    </button>
                  </div>
                )}
                <button
                  onClick={() => setExpandedId(expandedId === entry.id ? null : entry.id)}
                  className="text-obelisk-accent text-sm"
                >
                  {expandedId === entry.id ? "Hide command" : "Show suggested command"}
                </button>
              </div>
              {expandedId === entry.id && (
                <div className="px-6 pb-4 border-t border-slate-700/50 pt-3">
                  <p className="text-slate-400 text-sm mb-1">{entry.suggested_action}</p>
                  <pre className="text-xs bg-obelisk-dark p-3 rounded border border-slate-700 text-slate-300 whitespace-pre-wrap overflow-x-auto">
                    {entry.suggested_command || "(No command)"}
                  </pre>
                  {entry.status === "approved" && (
                    <p className="text-emerald-400 text-sm mt-2">Approved — you may execute the command above in your environment.</p>
                  )}
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
