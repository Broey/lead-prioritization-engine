import LeadBrief from "./LeadBrief.jsx";
import { normalizeRouteLabel } from "../utils/terminology.js";

export default function CallQueue({ title, instruction, leads, selectedLead, selectedId, onSelect, tone, profileUi, emptyMessage }) {
  const workflowLabel = tone === "warm" ? "Needs Review Workflow" : "Route to Sales Workflow";

  return (
    <section className={`workbench ${tone}`}>
      <div className="queue-panel">
        <div className="panel-heading">
          <div>
            <span className="eyebrow">{workflowLabel}</span>
            <h2>{title}</h2>
            <p>
              <strong>Shared next step:</strong> {instruction}
            </p>
          </div>
          <span className="panel-count">{leads.length} leads</span>
        </div>

        {leads.length ? (
          <div className="queue-list">
            {leads.map((lead) => (
              <button
                type="button"
                key={`${lead.id}-${lead.rank}`}
                className={`queue-row ${selectedId === lead.id ? "selected" : ""}`}
                onClick={() => onSelect(lead.id)}
              >
                <span className="rank">#{lead.rank}</span>
                <span className="queue-copy">
                  <strong>{lead.name || "Unknown Lead"}</strong>
                  <small className="queue-meta">
                    {lead.company || "Unknown Company"} | {lead.title || "Role not provided"}
                  </small>
                  <em>
                    <b>Why:</b> {lead.why_short || "No call rationale provided."}
                  </em>
                </span>
                <span className="queue-badges">
                  <ScoreBadge score={lead.score_label} />
                  <RouteBadge label={lead.route_label} />
                </span>
              </button>
            ))}
          </div>
        ) : (
          <div className="empty-state">{emptyMessage}</div>
        )}
      </div>

      <LeadBrief lead={selectedLead} sharedInstruction={instruction} profileUi={profileUi} />
    </section>
  );
}

function ScoreBadge({ score }) {
  return <span className="score-badge">Score {score || "N/A"}</span>;
}

function RouteBadge({ label }) {
  const normalized = normalizeRouteLabel(label);
  const tone = routeTone(normalized);
  return <span className={`route-badge ${tone}`}>{normalized}</span>;
}

function routeTone(label) {
  if (label === "Route to Sales") return "sales";
  if (label === "Needs Review") return "future";
  return "low";
}

