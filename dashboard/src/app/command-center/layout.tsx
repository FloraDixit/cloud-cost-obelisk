import type { Metadata } from "next";
import { CloudSidebar } from "./CloudSidebar";

export const metadata: Metadata = {
  title: "Cloud Savings Command Center — ConsultAI",
  description: "FinOps cloud cost optimization. Annualized savings, multi-cloud leakage, strategy table.",
};

export default function CommandCenterLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  return (
    <div className="flex min-h-[calc(100vh-3.5rem)] bg-white">
      <CloudSidebar />
      <div className="flex-1 overflow-auto">{children}</div>
    </div>
  );
}
