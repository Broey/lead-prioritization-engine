import ExportPanel from "./ExportPanel.jsx";

const EMPTY_SUMMARY = {
  total_leads: 0,
  call_now: 0,
  sales_qualified: 0,
  handoff_ready: 0,
  needs_enrichment_before_handoff: 0,
  routed_away: 0,
  future_follow_up: 0,
};

export default function CommandStrip({ summary, profileUi, onGenerateCallPlan, onExportCsv, disabled }) {
  const data = summary || EMPTY_SUMMARY;
  const labels = profileUi?.labels || {};
  const metrics = [
    ["Leads Analyzed", data.total_leads],
    [labels.sales_qualified || "Sales-qualified leads", data.sales_qualified ?? data.call_now],
    [labels.handoff_ready || "Handoff-ready leads", data.handoff_ready ?? data.territory_ready ?? 0],
    [labels.needs_enrichment || "Needs enrichment before handoff", data.needs_enrichment_before_handoff ?? data.missing_critical_context ?? 0],
    ["Needs Review", data.future_follow_up],
    ["Routed Away", data.routed_away],
  ];

  return (
    <section className="command-area">
      <div className="command-strip">
        {metrics.map(([label, value]) => (
          <div className="command-chip" key={label}>
            <span>{label}</span>
            <strong>{value}</strong>
          </div>
        ))}
      </div>
      <div className="toolbar-card">
        <div className="toolbar-copy">
          <span className="eyebrow">Actions</span>
          <p>Score a batch, review the ranked queues, then generate a handoff when ready.</p>
        </div>
        <div className="toolbar">
          <button className="primary-action" type="button" onClick={onGenerateCallPlan} disabled={disabled}>
            Generate Lead Handoff
          </button>
          <ExportPanel onExportCsv={onExportCsv} disabled={disabled} />
        </div>
      </div>
    </section>
  );
}
