export default function Home() {
  return (
    <div className="max-w-3xl mx-auto space-y-8">
      <section className="text-center py-12">
        <h1 className="text-4xl font-bold text-white tracking-tight">
          ConsultAI
        </h1>
        <p className="text-obelisk-muted mt-2 text-lg">
          Vertical AI-native industrial cost reduction. Obelisk model.
        </p>
        <p className="text-slate-300 mt-4 text-sm">
          Outcome-based automation · RAG-verified findings · Lean expert layer
        </p>
      </section>

      <section>
        <a
          href="/diagnosis"
          className="block p-6 rounded-xl bg-obelisk-slate border-2 border-obelisk-accent/40 hover:border-obelisk-accent transition-colors mb-4"
        >
          <h2 className="text-lg font-semibold text-white">Strategic Diagnosis — Industrial Cost Savings</h2>
          <p className="text-obelisk-muted text-sm mt-1">
            Total potential savings ticker, AI-identified procurement outliers, confidence scores, and human-in-the-loop approval.
          </p>
        </a>
      </section>
      <section className="grid gap-4 sm:grid-cols-2">
        <Card
          title="Executive Intelligence Dashboard"
          href="/executive"
          description="Single source of truth KPIs, proactive AI recommendations, natural language query, human-in-the-loop approvals."
        />
        <Card
          title="Engagements"
          href="/engagements"
          description="Create and manage engagements. Set scope and target outcomes."
        />
        <Card
          title="Cloud Savings Command Center"
          href="/command-center"
          description="Total annualized savings vs approved, Obelisk strategic view, approval queue with Approve/Modify/Reject, compliance badges."
        />
        <Card
          title="Findings"
          href="/findings"
          description="AI-generated findings with citations and verification status."
        />
        <Card
          title="Cost Levers"
          href="/levers"
          description="Explore levers by category: energy, materials, labor."
        />
        <Card
          title="Runbooks"
          href="/runbooks"
          description="Approved recommendations as executable runbooks."
        />
        <Card
          title="Audit Trail"
          href="/audit"
          description="Who did what, when. Sources for every claim."
        />
      </section>
    </div>
  );
}

function Card({
  title,
  href,
  description,
}: {
  title: string;
  href: string;
  description: string;
}) {
  return (
    <a
      href={href}
      className="block p-6 rounded-xl bg-obelisk-slate border border-slate-700/50 hover:border-obelisk-accent/50 transition-colors"
    >
      <h2 className="text-lg font-semibold text-white">{title}</h2>
      <p className="text-obelisk-muted text-sm mt-1">{description}</p>
    </a>
  );
}
