export default function AuditPage() {
  return (
    <div>
      <h1 className="text-2xl font-bold text-white">Audit Trail</h1>
      <p className="text-obelisk-muted mt-1">
        Who (human/agent) did what, when. Sources used for each claim.
      </p>
      <div className="mt-8 p-6 rounded-xl bg-obelisk-slate border border-slate-700/50">
        <p className="text-slate-400 text-sm">Audit log will list all agent runs and human validations with timestamps.</p>
      </div>
    </div>
  );
}
