import { useEffect, useMemo, useState } from "react";
import { normalizeRouteLabel } from "../utils/terminology.js";
import { buildLeadNoteKey, copyText, loadStoredNote, persistStoredNote } from "../utils/notes.js";

export default function LeadBrief({ lead, sharedInstruction, profileUi }) {
  const [note, setNote] = useState("");
  const [copyState, setCopyState] = useState("idle");
  const [notesOpen, setNotesOpen] = useState(false);
  const leadNoteKey = useMemo(() => buildLeadNoteKey(lead), [lead]);

  useEffect(() => {
    const storedNote = loadStoredNote(leadNoteKey);
    setNote(storedNote);
    setNotesOpen(Boolean(storedNote.trim()));
    setCopyState("idle");
  }, [leadNoteKey]);

  useEffect(() => {
    persistStoredNote(leadNoteKey, note);
  }, [leadNoteKey, note]);

  if (!lead) {
    return (
      <aside className="brief-panel empty-state">
        No leads in this queue.
      </aside>
    );
  }

  const routeLabel = normalizeRouteLabel(displayText(lead.route_label, "Unassigned"));
  const scoreLabel = displayText(lead.score_label, "N/A");
  const labels = profileUi?.labels || {};
  const keyRoutingDetailLabel = labels.key_routing_detail || "Key Routing Detail";
  const contextLabel = labels.context_label || "Lead Context";
  const projectContext = displayText(lead.project_description, "No lead context provided.");
  const whyThisMatters = displayText(lead.why, "No clear reason was provided.");
  const nextAction = displayText(lead.handoff_next_step || lead.next_step, sharedInstruction || "No next action provided.");
  const outreachAngle = displayText(lead.call_angle, "Lead with context, timing, and next-step priorities.");
  const routeClassName = routeTone(routeLabel);
  const routingDetail = bestRoutingDetail(lead);
  const locationRoutingNote = displayText(lead.location_routing_note, "");
  const hasNotes = note.trim().length > 0;

  async function handleCopyNote() {
    const copied = await copyText(note);
    setCopyState(copied ? "copied" : "idle");
  }

  return (
    <aside className="brief-panel">
      <div className="brief-top">
        <div>
          <span className="eyebrow">Selected Lead Brief</span>
          <h2>{displayText(lead.name, "Unknown Lead")}</h2>
          <div className="brief-subhead">
            <p>{displayText(lead.company, "Unknown Company")}</p>
            <span className="brief-divider">|</span>
            <small>{displayText(lead.title, "Role not provided")}</small>
          </div>
        </div>
        <div className="brief-badges">
          <span className="score-badge">Score {scoreLabel}</span>
          <span className={`route-badge ${routeClassName}`}>{routeLabel}</span>
        </div>
      </div>

      <div className="brief-highlight">
        <div>
          <span className="brief-highlight-label">Why This Lead Matters</span>
          <p>{whyThisMatters}</p>
        </div>
        <div>
          <span className="brief-highlight-label">Recommended Next Action</span>
          <p>{nextAction}</p>
        </div>
      </div>

      <div className="contact-grid">
        <ContactCard label="Email" value={lead.email} hrefPrefix="mailto:" />
        <ContactCard label="Phone" value={lead.phone_number} hrefPrefix="tel:" />
      </div>

      {routingDetail ? <BriefSection title={keyRoutingDetailLabel}>{routingDetail}</BriefSection> : null}
      {!routingDetail && locationRoutingNote ? <BriefSection title={keyRoutingDetailLabel}>{locationRoutingNote}</BriefSection> : null}
      <BriefSection title={contextLabel}>{projectContext}</BriefSection>
      {displayText(lead.missing_handoff_fields_display, "") ? (
        <BriefSection title="Missing / Needed Detail">{displayText(lead.missing_handoff_fields_display, "")}</BriefSection>
      ) : null}
      <BriefSection title="Suggested Outreach Angle">{outreachAngle}</BriefSection>

      <details className="brief-detail">
        <summary>Audit Rationale</summary>
        <p>{displayText(lead.reasoning, "No audit rationale captured.")}</p>
      </details>
      <details className="brief-detail">
        <summary>Scoring Breakdown</summary>
        <p>{displayText(lead.score_breakdown, "No scoring breakdown captured.")}</p>
      </details>
      <details className="brief-detail" open={notesOpen} onToggle={(event) => setNotesOpen(event.currentTarget.open)}>
        <summary>
          CRM Notes {hasNotes ? <span className="note-state-badge">Saved</span> : <span className="note-state-badge empty">Empty</span>}
        </summary>
        <div className="note-editor">
          <div className="note-toolbar">
            <span className="muted">Saved locally for this lead in this browser.</span>
            <button className="inline-action" type="button" onClick={handleCopyNote} disabled={!note.trim()}>
              {copyState === "copied" ? "Copied" : "Copy note"}
            </button>
          </div>
          <label className="note-field">
            <span>Lead Notes</span>
            <textarea
              className="note-textarea"
              value={note}
              onChange={(event) => setNote(event.target.value)}
              placeholder="Capture outreach notes, routing context, objections, and CRM-ready follow-up."
              rows={5}
            />
          </label>
        </div>
      </details>
    </aside>
  );
}

function BriefSection({ title, children }) {
  return (
    <section className="brief-section">
      <h3>{title}</h3>
      <p>{children}</p>
    </section>
  );
}

function ContactCard({ label, value, hrefPrefix }) {
  const text = displayText(value, "Not provided");
  const canLink = value !== null && value !== undefined && String(value).trim() !== "";

  return (
    <div className="contact-card">
      <span>{label}</span>
      {canLink ? (
        <a href={`${hrefPrefix}${value}`} className="contact-link">
          {text}
        </a>
      ) : (
        <strong>{text}</strong>
      )}
    </div>
  );
}

function displayText(value, fallback) {
  if (value === null || value === undefined) return fallback;
  const cleaned = String(value).trim();
  if (!cleaned || cleaned.toLowerCase() === "null" || cleaned.toLowerCase() === "undefined" || cleaned.toLowerCase() === "nan") {
    return fallback;
  }
  return cleaned;
}

function routeTone(label) {
  if (label === "Route to Sales") return "sales";
  if (label === "Needs Review") return "future";
  return "low";
}

function bestRoutingDetail(lead) {
  const candidates = [
    lead?.key_routing_detail_display,
    lead?.project_location_display,
    lead?.project_location,
    lead?.project_address,
    lead?.address,
    lead?.location,
    [lead?.city, lead?.state || lead?.province || lead?.region].filter(Boolean).join(", "),
  ];
  for (const value of candidates) {
    if (value === null || value === undefined) continue;
    const text = String(value).trim();
    if (text && text.toLowerCase() !== "nan" && text.toLowerCase() !== "null" && text.toLowerCase() !== "undefined") {
      return text;
    }
  }
  return "";
}
