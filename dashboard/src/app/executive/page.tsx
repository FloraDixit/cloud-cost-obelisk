"use client";

import { useState } from "react";
import { TrendingUp, TrendingDown, Sparkles, ChevronDown } from "lucide-react";

const kpis = [
  { label: "ROI Realized", value: "2.4x", delta: "+0.3x vs target", positive: true },
  { label: "Cost Reduction", value: "$1.2M", delta: "-18% YoY", positive: true },
  { label: "Pricing Optimization Lift", value: "12%", delta: "+2% QoQ", positive: true },
];

const recommendations = [
  {
    id: "1",
    priority: 1,
    title: "Accelerate Reserved Instance commitment for prod fleet",
    impact: "$340k/yr",
    impactPositive: true,
    reasoning: "Usage analysis of prod-* instances shows 94% steady-state. 1-year RI would capture 72% savings with minimal commitment risk. Data sources: CloudWatch metrics (30d), Cost Explorer (90d).",
  },
  {
    id: "2",
    priority: 2,
    title: "Right-size EBS gp3 volumes in staging environment",
    impact: "$24k/yr",
    impactPositive: true,
    reasoning: "17 gp3 volumes in staging show <15% utilization. Downgrade to smaller tiers or gp2 with baseline IOPS. Verified via CloudWatch disk metrics. Low risk.",
  },
  {
    id: "3",
    priority: 3,
    title: "Review S3 Intelligent-Tiering eligibility for analytics buckets",
    impact: "$18k/yr",
    impactPositive: true,
    reasoning: "analytics-* buckets show 60% of objects untouched in 90d. Standard tier over-provisioned. Recommendation: lifecycle policy to Intelligent-Tiering. No retrieval cost impact expected.",
  },
  {
    id: "4",
    priority: 4,
    title: "Flag EC2 Spot interruption risk for batch workloads",
    impact: "Operational",
    impactPositive: false,
    reasoning: "Batch jobs using Spot have 12% interruption rate. Consider diversified instance types or Savings Plans for critical path. Data: Spot Instance Advisor, historical interruption logs.",
  },
];

export default function ExecutivePage() {
  const [expandedTrace, setExpandedTrace] = useState<string | null>(null);

  return (
    <div className="space-y-14">
      {/* Hero: Single Source of Truth — 3 KPIs */}
      <header>
        <h1 className="text-[10px] font-bold uppercase tracking-[0.25em] text-slate-500 mb-6">
          Single Source of Truth
        </h1>
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-8">
          {kpis.map((kpi) => (
            <div
              key={kpi.label}
              className="rounded-xl border border-slate-800/80 bg-slate-900/40 px-6 py-6 hover:border-slate-700 transition-colors"
            >
              <p className="text-xs font-medium uppercase tracking-wider text-slate-500 mb-2">
                {kpi.label}
              </p>
              <p className="text-3xl font-bold text-slate-100 tabular-nums tracking-tight">
                {kpi.value}
              </p>
              <p
                className={`mt-2 text-sm font-medium tabular-nums flex items-center gap-1 ${
                  kpi.positive ? "text-strategic-green" : "text-strategic-red"
                }`}
              >
                {kpi.positive ? (
                  <TrendingUp className="h-4 w-4 stroke-[1.5]" />
                ) : (
                  <TrendingDown className="h-4 w-4 stroke-[1.5]" />
                )}
                {kpi.delta}
              </p>
            </div>
          ))}
        </div>
      </header>

      {/* Agentic Insights Feed — Proactive Recommendations */}
      <section>
        <h2 className="text-[10px] font-bold uppercase tracking-[0.25em] text-slate-500 mb-6">
          Proactive Recommendations
        </h2>
        <ul className="space-y-4">
          {recommendations.map((rec) => (
            <li
              key={rec.id}
              className="group rounded-xl border border-slate-800/80 bg-slate-900/40 px-6 py-5 hover:border-slate-700 transition-colors"
            >
              <div className="flex items-start justify-between gap-4">
                <div className="min-w-0 flex-1">
                  <div className="flex items-center gap-2">
                    <span className="flex h-5 w-5 shrink-0 items-center justify-center rounded bg-slate-800 text-[10px] font-bold text-slate-400">
                      {rec.priority}
                    </span>
                    <h3 className="text-sm font-semibold text-slate-100 leading-snug">
                      {rec.title}
                    </h3>
                  </div>
                  <div className="mt-2 flex items-center gap-3">
                    <span
                      className={`text-sm font-semibold tabular-nums ${
                        rec.impactPositive ? "text-strategic-green" : "text-strategic-red"
                      }`}
                    >
                      {rec.impact}
                    </span>
                    <button
                      onMouseEnter={() => setExpandedTrace(rec.id)}
                      onMouseLeave={() => setExpandedTrace(null)}
                      className="relative inline-flex items-center gap-1 text-xs font-medium text-slate-500 hover:text-slate-300 transition-colors"
                    >
                      <Sparkles className="h-3.5 w-3.5 stroke-[1.5]" />
                      Reasoning Trace
                      <ChevronDown
                        className={`h-3.5 w-3.5 transition-transform ${
                          expandedTrace === rec.id ? "rotate-180" : ""
                        }`}
                      />
                      {expandedTrace === rec.id && (
                        <div
                          className="absolute left-0 top-full z-10 mt-2 w-full max-w-lg rounded-lg border border-slate-700 bg-slate-800 px-4 py-3 shadow-xl"
                          onMouseEnter={() => setExpandedTrace(rec.id)}
                          onMouseLeave={() => setExpandedTrace(null)}
                        >
                          <p className="text-xs text-slate-300 leading-relaxed">{rec.reasoning}</p>
                          <p className="mt-2 text-[10px] text-slate-500">
                            AI logic · Data citations
                          </p>
                        </div>
                      )}
                    </button>
                  </div>
                </div>
              </div>
            </li>
          ))}
        </ul>
      </section>
    </div>
  );
}
