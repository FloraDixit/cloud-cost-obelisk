"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  LayoutDashboard,
  Cloud,
  Table2,
  FileCheck,
  Target,
  ChevronRight,
} from "lucide-react";

const nav = [
  { href: "/command-center", label: "Savings Overview", icon: LayoutDashboard },
  { href: "/cloud-audit", label: "Audit & Approvals", icon: FileCheck },
  { href: "/diagnosis", label: "Strategic Diagnosis", icon: Target },
];

export function CloudSidebar() {
  const pathname = usePathname();
  return (
    <aside className="w-56 shrink-0 border-r border-slate-200 bg-white flex flex-col">
      <div className="p-6 border-b border-slate-200">
        <Link href="/command-center" className="flex items-center gap-2 text-navy font-semibold">
          <Cloud className="h-5 w-5 text-navy" />
          <span>Cloud Cost</span>
        </Link>
        <p className="text-[10px] font-bold uppercase tracking-[0.15em] text-slate-500 mt-1.5">FinOps</p>
      </div>
      <nav className="p-4 flex-1">
        <p className="px-4 py-2 text-[10px] font-bold uppercase tracking-[0.15em] text-slate-500">
          Navigation
        </p>
        {nav.map(({ href, label, icon: Icon }) => {
          const active = pathname === href;
          return (
            <Link
              key={href}
              href={href}
              className={`flex items-center gap-2.5 px-4 py-3 rounded-xl text-sm transition-colors ${
                active
                  ? "bg-navy text-white"
                  : "text-slate-500 hover:bg-slate-50 hover:text-navy"
              }`}
            >
              <Icon className="h-4 w-4 shrink-0" />
              <span>{label}</span>
              <ChevronRight className="h-3.5 w-3.5 ml-auto opacity-50" />
            </Link>
          );
        })}
      </nav>
      <div className="p-4 border-t border-slate-200">
        <Link
          href="/"
          className="text-xs text-slate-500 hover:text-navy transition-colors"
        >
          ← Back to ConsultAI
        </Link>
      </div>
    </aside>
  );
}
