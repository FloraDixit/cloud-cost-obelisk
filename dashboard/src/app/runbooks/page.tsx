export default function RunbooksPage() {
  return (
    <div>
      <h1 className="text-2xl font-bold text-white">Runbooks</h1>
      <p className="text-obelisk-muted mt-1">
        Approved recommendations as executable step-by-step runbooks.
      </p>
      <div className="mt-8 p-6 rounded-xl bg-obelisk-slate border border-slate-700/50">
        <p className="text-slate-400 text-sm">No runbooks yet. Approve findings to generate runbooks.</p>
      </div>
    </div>
  );
}
