"use client";

import Link from "next/link";

const links = [
  { href: "/", label: "Home" },
  { href: "/executive", label: "Executive" },
  { href: "/diagnosis", label: "Strategic Diagnosis" },
  { href: "/cloud-audit", label: "Cloud Audit (HITL)" },
  { href: "/command-center", label: "Command Center" },
  { href: "/engagements", label: "Engagements" },
  { href: "/findings", label: "Findings" },
  { href: "/levers", label: "Cost Levers" },
  { href: "/runbooks", label: "Runbooks" },
  { href: "/audit", label: "Audit" },
];

export function Nav() {
  return (
    <header className="border-b border-slate-700/50 bg-obelisk-slate/80 backdrop-blur">
      <nav className="container mx-auto px-4 flex items-center gap-6 h-14">
        <Link href="/" className="font-semibold text-obelisk-accent">
          ConsultAI
        </Link>
        {links.map(({ href, label }) => (
          <Link
            key={href}
            href={href}
            className="text-slate-300 hover:text-white text-sm transition-colors"
          >
            {label}
          </Link>
        ))}
      </nav>
    </header>
  );
}
