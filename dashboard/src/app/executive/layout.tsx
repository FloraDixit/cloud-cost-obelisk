import type { Metadata } from "next";
import ExecutiveShell from "./ExecutiveShell";

export const metadata: Metadata = {
  title: "Executive Intelligence Dashboard — ConsultAI",
  description: "Single source of truth. Proactive AI recommendations. Human-in-the-loop approvals.",
};

export default function ExecutiveLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  return <ExecutiveShell>{children}</ExecutiveShell>;
}
