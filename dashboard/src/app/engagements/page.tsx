export default function EngagementsPage() {
  return (
    <div>
      <h1 className="text-2xl font-bold text-white">Engagements</h1>
      <p className="text-obelisk-muted mt-1">
        Create engagement, set scope (site, cost categories), attach data.
      </p>
      <div className="mt-8 p-6 rounded-xl bg-obelisk-slate border border-slate-700/50">
        <p className="text-slate-400 text-sm">No engagements yet. Create one to link outcomes and findings.</p>
      </div>
    </div>
  );
}
