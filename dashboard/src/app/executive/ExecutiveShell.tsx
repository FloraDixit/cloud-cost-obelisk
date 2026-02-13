"use client";

import { useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  LayoutDashboard,
  Cloud,
  FileCheck,
  Target,
  FolderKanban,
  FileSearch,
  Gauge,
  BookOpen,
  ListChecks,
  ChevronLeft,
  ChevronRight,
} from "lucide-react";

const nav = [
  { href: "/executive", label: "Executive", icon: LayoutDashboard },
  { href: "/command-center", label: "Command Center", icon: Cloud },
  { href: "/cloud-audit", label: "Cloud Audit", icon: FileCheck },
  { href: "/diagnosis", label: "Diagnosis", icon: Target },
  { href: "/engagements", label: "Engagements", icon: FolderKanban },
  { href: "/findings", label: "Findings", icon: FileSearch },
  { href: "/levers", label: "Levers", icon: Gauge },
  { href: "/runbooks", label: "Runbooks", icon: BookOpen },
  { href: "/audit", label: "Audit", icon: ListChecks },
];

const pendingItems = [
  { id: "1", title: "Rightsize EC2 m5.4xlarge → m5.2xlarge", savings: "$12.4k/yr", risk: "Low" },
  { id: "2", title: "S3 Intelligent-Tiering for analytics bucket", savings: "$8.2k/yr", risk: "Low" },
  { id: "3", title: "Reserved Instance purchase (3-year)", savings: "$45k/yr", risk: "Medium" },
];

export default function ExecutiveShell({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  const [sidebarCollapsed, setSidebarCollapsed] = useState(true);
  const [approvalsCollapsed, setApprovalsCollapsed] = useState(false);
  const pathname = usePathname();

  return (
    <div className="-mx-4 -my-8 min-h-[calc(100vh-3.5rem)] flex bg-slate-950">
      {/* Collapsible Icon Navigation */}
      <aside
        className={`shrink-0 flex flex-col border-r border-slate-800/80 bg-slate-900/50 transition-all duration-200 ${
          sidebarCollapsed ? "w-14" : "w-48"
        }`}
      >
        <div className="flex h-12 items-center justify-between border-b border-slate-800/80 px-3">
          {!sidebarCollapsed && (
            <Link href="/executive" className="text-xs font-bold uppercase tracking-widest text-slate-400">
              ConsultAI
            </Link>
          )}
          <button
            onClick={() => setSidebarCollapsed(!sidebarCollapsed)}
            className="p-1.5 rounded text-slate-500 hover:bg-slate-800 hover:text-slate-300 transition-colors"
            aria-label={sidebarCollapsed ? "Expand sidebar" : "Collapse sidebar"}
          >
            {sidebarCollapsed ? (
              <ChevronRight className="h-4 w-4 stroke-[1.5]" />
            ) : (
              <ChevronLeft className="h-4 w-4 stroke-[1.5]" />
            )}
          </button>
        </div>
        <nav className="flex-1 overflow-hidden py-3">
          {nav.map(({ href, label, icon: Icon }) => {
            const active = pathname === href;
            return (
              <Link
                key={href}
                href={href}
                title={sidebarCollapsed ? label : undefined}
                className={`flex items-center gap-3 px-3 py-2.5 mx-2 rounded-lg text-slate-400 transition-colors ${
                  active ? "bg-navy text-white" : "hover:bg-slate-800/80 hover:text-slate-200"
                }`}
              >
                <Icon className="h-5 w-5 shrink-0 stroke-[1.5]" />
                {!sidebarCollapsed && <span className="text-sm font-medium truncate">{label}</span>}
              </Link>
            );
          })}
        </nav>
        {!sidebarCollapsed && (
          <div className="border-t border-slate-800/80 p-3">
            <Link href="/" className="text-xs text-slate-500 hover:text-slate-400 transition-colors">
              ← Home
            </Link>
          </div>
        )}
      </aside>

      {/* Main Content + Command Bar */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* Global Command Bar */}
        <header className="shrink-0 border-b border-slate-800/80 bg-slate-900/30 px-6 py-4">
          <div className="max-w-2xl mx-auto">
            <div className="relative">
              <input
                type="text"
                placeholder="Ask your AI Consultant a strategic question..."
                className="w-full rounded-lg border border-slate-700 bg-slate-800/50 px-5 py-3.5 pr-12 text-sm text-slate-100 placeholder:text-slate-500 focus:border-navy focus:outline-none focus:ring-1 focus:ring-navy/50 transition-colors"
              />
              <kbd className="absolute right-4 top-1/2 -translate-y-1/2 text-[10px] text-slate-500 font-mono">
                ↵
              </kbd>
            </div>
          </div>
        </header>

        {/* Scrollable Content Area */}
        <div className="flex-1 flex overflow-hidden">
          <main className="flex-1 overflow-y-auto min-w-0">
            <div className="max-w-2xl mx-auto px-6 py-10">{children}</div>
          </main>

          {/* Pending Approvals Sidebar (HITL) */}
          <aside
            className={`shrink-0 flex flex-col border-l border-slate-800/80 bg-slate-900/30 transition-all duration-200 ${
              approvalsCollapsed ? "w-12" : "w-72"
            }`}
          >
            <div className="flex h-12 items-center justify-between border-b border-slate-800/80 px-3">
              {!approvalsCollapsed && (
                <h3 className="text-xs font-bold uppercase tracking-widest text-slate-500">
                  Pending Approvals
                </h3>
              )}
              <button
                onClick={() => setApprovalsCollapsed(!approvalsCollapsed)}
                className="p-1.5 rounded text-slate-500 hover:bg-slate-800 hover:text-slate-300 transition-colors"
                aria-label={approvalsCollapsed ? "Expand approvals" : "Collapse approvals"}
              >
                {approvalsCollapsed ? (
                  <ChevronLeft className="h-4 w-4 stroke-[1.5]" />
                ) : (
                  <ChevronRight className="h-4 w-4 stroke-[1.5]" />
                )}
              </button>
            </div>
            {!approvalsCollapsed && (
              <div className="flex-1 overflow-y-auto p-4 space-y-3">
                {pendingItems.map((item) => (
                  <div
                    key={item.id}
                    className="rounded-lg border border-slate-700/80 bg-slate-800/30 p-4 hover:border-slate-600 transition-colors"
                  >
                    <p className="text-sm font-medium text-slate-200 leading-snug">{item.title}</p>
                    <div className="mt-2 flex items-center justify-between">
                      <span className="text-xs font-semibold text-strategic-green tabular-nums">
                        {item.savings}
                      </span>
                      <span
                        className={`text-[10px] font-medium uppercase tracking-wider ${
                          item.risk === "Low" ? "text-slate-500" : "text-amber-500"
                        }`}
                      >
                        {item.risk}
                      </span>
                    </div>
                    <div className="mt-3 flex gap-2">
                      <button className="flex-1 rounded bg-strategic-green px-2 py-1.5 text-xs font-semibold text-white hover:bg-emerald-600 transition-colors">
                        Approve
                      </button>
                      <button className="rounded border border-slate-600 px-2 py-1.5 text-xs font-medium text-slate-400 hover:bg-slate-700/50 transition-colors">
                        Review
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </aside>
        </div>
      </div>
    </div>
  );
}
