"use client";

import { useState } from "react";

type Citation = { chunk_id: string; source: string; content: string; score: number };
type AgentResult = {
  content: string;
  source_chunks: Citation[];
  premise_validation?: Array<{ premise: string; verified: boolean }>;
  verified: boolean;
};

export default function FindingsPage() {
  const [query, setQuery] = useState("");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<AgentResult | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function runDiscovery() {
    if (!query.trim()) return;
    setLoading(true);
    setError(null);
    setResult(null);
    try {
      const res = await fetch("/api/backend/agents/discovery", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ query: query.trim(), industry: "manufacturing" }),
      });
      if (!res.ok) throw new Error(await res.text());
      const data = await res.json();
      setResult(data);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Request failed");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div>
      <h1 className="text-2xl font-bold text-white">Findings</h1>
      <p className="text-obelisk-muted mt-1">
        AI-generated findings with citations and verification status. RAG-grounded.
      </p>

      <div className="mt-8 flex gap-2">
        <input
          type="text"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Discovery question or scope..."
          className="flex-1 rounded-lg bg-obelisk-slate border border-slate-600 px-4 py-2 text-white placeholder-slate-500 focus:border-obelisk-accent outline-none"
        />
        <button
          onClick={runDiscovery}
          disabled={loading}
          className="rounded-lg bg-obelisk-accent px-4 py-2 font-medium text-white hover:opacity-90 disabled:opacity-50"
        >
          {loading ? "Running…" : "Run discovery"}
        </button>
      </div>

      {error && (
        <div className="mt-4 p-4 rounded-lg bg-red-900/20 border border-red-800 text-red-300 text-sm">
          {error}
        </div>
      )}

      {result && (
        <div className="mt-8 space-y-6">
          <div className="p-6 rounded-xl bg-obelisk-slate border border-slate-700/50">
            <div className="flex items-center gap-2 mb-2">
              <span
                className={`text-xs font-medium px-2 py-0.5 rounded ${
                  result.verified ? "bg-emerald-900/40 text-emerald-300" : "bg-amber-900/40 text-amber-300"
                }`}
              >
                {result.verified ? "Verified" : "Unverified"}
              </span>
            </div>
            <p className="text-slate-200 whitespace-pre-wrap">{result.content}</p>
          </div>
          {result.source_chunks?.length > 0 && (
            <div>
              <h3 className="text-sm font-semibold text-slate-300 mb-2">Citations</h3>
              <ul className="space-y-2">
                {result.source_chunks.map((c, i) => (
                  <li
                    key={c.chunk_id || i}
                    className="p-3 rounded-lg bg-obelisk-dark border border-slate-700 text-sm"
                  >
                    <span className="text-obelisk-muted">{c.source}</span>
                    <p className="text-slate-400 mt-1 line-clamp-2">{c.content}</p>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
