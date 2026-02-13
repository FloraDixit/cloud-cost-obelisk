"use client";

import { useState, useCallback } from "react";

const CONFIDENCE_EXPERT_THRESHOLD = 85;
const CURRENCY = "EUR";

type CitationRef = { chunk_id: string; source: string; excerpt: string; score: number };
type SavingsFinding = {
  line_item: string;
  client_spend: number;
  benchmark_ref: number | null;
  benchmark_note: string | null;
  waste_pct: number;
  potential_savings: number;
  confidence_pct: number;
  citations: CitationRef[];
  verification_citations: CitationRef[];
};
type ProcurementResult = {
  summary: { total_potential_savings: number; findings_count: number; waste_threshold_pct: number };
  findings: SavingsFinding[];
  all_citations: CitationRef[];
};

type ReviewStatus = "pending" | "approved" | "rejected";

export default function DiagnosisPage() {
  const [file, setFile] = useState<File | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<ProcurementResult | null>(null);
  const [reviewStatus, setReviewStatus] = useState<Record<string, ReviewStatus>>({});

  const runAnalysis = useCallback(async () => {
    if (!file) return;
    setLoading(true);
    setError(null);
    setResult(null);
    setReviewStatus({});
    const form = new FormData();
    form.append("file", file);
    try {
      const res = await fetch("/api/backend/agents/procurement/analyze?industry=manufacturing", {
        method: "POST",
        body: form,
      });
      if (!res.ok) throw new Error(await res.text());
      const data: ProcurementResult = await res.json();
      setResult(data);
      const initial: Record<string, ReviewStatus> = {};
      data.findings.forEach((f, i) => {
        initial[findingKey(f, i)] = "pending";
      });
      setReviewStatus(initial);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Analysis failed");
    } finally {
      setLoading(false);
    }
  }, [file]);

  const setFindingReview = useCallback((key: string, status: ReviewStatus) => {
    setReviewStatus((prev) => ({ ...prev, [key]: status }));
  }, []);

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-bold text-white">Strategic Diagnosis</h1>
        <p className="text-obelisk-muted mt-1">
          Industrial cost savings: AI-identified procurement outliers. Review and approve recommendations below.
        </p>
      </div>

      {/* Upload & run */}
      <section className="p-6 rounded-xl bg-obelisk-slate border border-slate-700/50">
        <h2 className="text-sm font-semibold text-slate-300 uppercase tracking-wider mb-3">
          Run procurement analysis
        </h2>
        <div className="flex flex-wrap items-center gap-3">
          <label className="flex items-center gap-2 cursor-pointer">
            <span className="text-slate-400 text-sm">Client spending CSV</span>
            <input
              type="file"
              accept=".csv"
              className="text-sm text-slate-300 file:mr-2 file:py-2 file:px-4 file:rounded file:border-0 file:bg-obelisk-accent file:text-white file:font-medium"
              onChange={(e) => setFile(e.target.files?.[0] ?? null)}
            />
          </label>
          <button
            onClick={runAnalysis}
            disabled={!file || loading}
            className="rounded-lg bg-obelisk-accent px-4 py-2 font-medium text-white hover:opacity-90 disabled:opacity-50"
          >
            {loading ? "Analyzing…" : "Analyze"}
          </button>
        </div>
        {error && (
          <p className="mt-3 text-sm text-red-400">{error}</p>
        )}
      </section>

      {result && (
        <>
          {/* Total Potential Savings ticker */}
          <section className="rounded-xl border border-emerald-500/30 bg-emerald-950/20 overflow-hidden">
            <div className="px-6 py-4 flex items-center justify-between">
              <span className="text-slate-300 font-medium">Total Potential Savings</span>
              <span className="text-3xl font-bold tabular-nums text-emerald-400">
                {result.summary.total_potential_savings.toLocaleString("en-US", {
                  minimumFractionDigits: 2,
                  maximumFractionDigits: 2,
                })}{" "}
                {CURRENCY}
              </span>
            </div>
            <div className="px-6 pb-3 text-sm text-slate-400">
              {result.summary.findings_count} outlier{result.summary.findings_count !== 1 ? "s" : ""} identified
              · Threshold: {result.summary.waste_threshold_pct}% waste
            </div>
          </section>

          {/* Human-in-the-Loop: table with approve/reject + confidence */}
          <section className="rounded-xl bg-obelisk-slate border border-slate-700/50 overflow-hidden">
            <h2 className="px-6 py-4 text-sm font-semibold text-slate-200 border-b border-slate-700/50">
              AI-identified procurement outliers — Human review required
            </h2>
            <div className="overflow-x-auto">
              <table className="w-full text-left">
                <thead>
                  <tr className="border-b border-slate-700/50">
                    <th className="px-6 py-3 text-xs font-semibold text-slate-400 uppercase tracking-wider">
                      Line item
                    </th>
                    <th className="px-6 py-3 text-xs font-semibold text-slate-400 uppercase tracking-wider">
                      Client spend
                    </th>
                    <th className="px-6 py-3 text-xs font-semibold text-slate-400 uppercase tracking-wider">
                      Benchmark
                    </th>
                    <th className="px-6 py-3 text-xs font-semibold text-slate-400 uppercase tracking-wider">
                      Waste %
                    </th>
                    <th className="px-6 py-3 text-xs font-semibold text-slate-400 uppercase tracking-wider">
                      Potential savings
                    </th>
                    <th className="px-6 py-3 text-xs font-semibold text-slate-400 uppercase tracking-wider">
                      Confidence
                    </th>
                    <th className="px-6 py-3 text-xs font-semibold text-slate-400 uppercase tracking-wider">
                      Status
                    </th>
                    <th className="px-6 py-3 text-xs font-semibold text-slate-400 uppercase tracking-wider">
                      Action
                    </th>
                  </tr>
                </thead>
                <tbody>
                  {result.findings.map((finding, i) => {
                    const key = findingKey(finding, i);
                    const status = reviewStatus[key] ?? "pending";
                    const needsExpertReview = finding.confidence_pct < CONFIDENCE_EXPERT_THRESHOLD;
                    return (
                      <tr
                        key={key}
                        className="border-b border-slate-700/30 hover:bg-slate-800/30"
                      >
                        <td className="px-6 py-3 text-slate-200 font-medium">
                          {finding.line_item}
                        </td>
                        <td className="px-6 py-3 text-slate-300 tabular-nums">
                          {finding.client_spend.toLocaleString("en-US", {
                            minimumFractionDigits: 2,
                            maximumFractionDigits: 2,
                          })}{" "}
                          {CURRENCY}
                        </td>
                        <td className="px-6 py-3 text-slate-300 tabular-nums">
                          {finding.benchmark_ref != null
                            ? `${finding.benchmark_ref.toFixed(2)} ${CURRENCY}`
                            : finding.benchmark_note ?? "—"}
                        </td>
                        <td className="px-6 py-3 text-amber-400 tabular-nums">
                          {(finding.waste_pct * 100).toFixed(1)}%
                        </td>
                        <td className="px-6 py-3 text-emerald-400 tabular-nums font-medium">
                          {finding.potential_savings.toFixed(2)} {CURRENCY}
                        </td>
                        <td className="px-6 py-3">
                          <span
                            className={
                              finding.confidence_pct >= CONFIDENCE_EXPERT_THRESHOLD
                                ? "text-emerald-400"
                                : "text-amber-400"
                            }
                          >
                            {finding.confidence_pct.toFixed(1)}%
                          </span>
                          {needsExpertReview && (
                            <div className="mt-1">
                              <span className="inline-block text-xs font-medium px-2 py-0.5 rounded bg-amber-900/50 text-amber-300 border border-amber-700/50">
                                Requires Expert Review
                              </span>
                            </div>
                          )}
                        </td>
                        <td className="px-6 py-3">
                          <StatusBadge status={status} />
                        </td>
                        <td className="px-6 py-3">
                          <div className="flex gap-2">
                            <button
                              onClick={() => setFindingReview(key, "approved")}
                              className="px-3 py-1.5 rounded text-sm font-medium bg-emerald-600/80 text-white hover:bg-emerald-600"
                            >
                              Approve
                            </button>
                            <button
                              onClick={() => setFindingReview(key, "rejected")}
                              className="px-3 py-1.5 rounded text-sm font-medium bg-red-900/60 text-red-200 hover:bg-red-800/60"
                            >
                              Reject
                            </button>
                          </div>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
            <div className="px-6 py-3 border-t border-slate-700/50 text-sm text-slate-400">
              Approve recommendations to include in runbooks. Items below {CONFIDENCE_EXPERT_THRESHOLD}% confidence
              are marked for expert review before approval.
            </div>
          </section>
        </>
      )}

      {!result && !loading && (
        <div className="p-8 rounded-xl bg-obelisk-slate/50 border border-slate-700/50 border-dashed text-center text-slate-500">
          Upload a client spending CSV and run analysis to see the Strategic Diagnosis view.
        </div>
      )}
    </div>
  );
}

function findingKey(f: SavingsFinding, i: number) {
  return `${f.line_item}-${i}`;
}

function StatusBadge({ status }: { status: ReviewStatus }) {
  const styles = {
    pending: "bg-slate-700/60 text-slate-300",
    approved: "bg-emerald-900/50 text-emerald-300",
    rejected: "bg-red-900/40 text-red-300",
  };
  const labels = { pending: "Pending", approved: "Approved", rejected: "Rejected" };
  return (
    <span className={`inline-block text-xs font-medium px-2 py-1 rounded ${styles[status]}`}>
      {labels[status]}
    </span>
  );
}
