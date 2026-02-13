export default function LeversPage() {
  const categories = [
    { id: "energy", label: "Energy", description: "Utilities, efficiency, tariffs" },
    { id: "materials", label: "Materials", description: "Raw materials, waste, sourcing" },
    { id: "labor", label: "Labor", description: "Productivity, overtime, skills" },
    { id: "maintenance", label: "Maintenance", description: "Preventive, downtime, spare parts" },
  ];

  return (
    <div>
      <h1 className="text-2xl font-bold text-white">Cost Levers</h1>
      <p className="text-obelisk-muted mt-1">
        Explore levers by category. Each tied to outcome and evidence.
      </p>
      <div className="mt-8 grid gap-4 sm:grid-cols-2">
        {categories.map((cat) => (
          <div
            key={cat.id}
            className="p-6 rounded-xl bg-obelisk-slate border border-slate-700/50"
          >
            <h2 className="font-semibold text-white">{cat.label}</h2>
            <p className="text-obelisk-muted text-sm mt-1">{cat.description}</p>
          </div>
        ))}
      </div>
    </div>
  );
}
