const TABS = [
  ["call-now", "Route to Sales"],
  ["future", "Needs Review"],
  ["call-plan", "Lead Handoff"],
  ["audit", "Audit / Routing"],
];

export default function WorkflowTabs({ activeTab, onChange }) {
  return (
    <nav className="workflow-tabs" aria-label="Workflow tabs">
      {TABS.map(([id, label]) => (
        <button
          key={id}
          type="button"
          className={activeTab === id ? "active" : ""}
          onClick={() => onChange(id)}
        >
          {label}
        </button>
      ))}
    </nav>
  );
}
