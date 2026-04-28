import { useEffect, useMemo, useState } from "react";
import { buildBatchNotesKey, copyText, loadStoredNote, persistStoredNote } from "../utils/notes.js";
import { normalizeRouteLabel } from "../utils/terminology.js";

export default function CallPlan({ callPlan, summary, profile, profileUi, source, fullWorklist, onGenerate, disabled }) {
  const [batchNote, setBatchNote] = useState("");
  const [copyState, setCopyState] = useState("idle");
  const [copyTextState, setCopyTextState] = useState("idle");
  const batchNoteKey = useMemo(
    () => buildBatchNotesKey({ profile, source, fullWorklist }),
    [fullWorklist, profile, source],
  );

  useEffect(() => {
    setBatchNote(loadStoredNote(batchNoteKey));
    setCopyState("idle");
    setCopyTextState("idle");
  }, [batchNoteKey]);

  useEffect(() => {
    persistStoredNote(batchNoteKey, batchNote);
  }, [batchNote, batchNoteKey]);

  if (!callPlan) {
    return (
      <section className="artifact-panel empty-artifact">
        <div>
          <span className="eyebrow">Lead Handoff</span>
          <h2>No lead handoff generated yet.</h2>
          <p>Generate a lead handoff after reviewing the scored leads.</p>
        </div>
        <button className="primary-action" type="button" onClick={onGenerate} disabled={disabled}>
          Generate Lead Handoff
        </button>
      </section>
    );
  }

  const sections = callPlan.sections;
  const ui = sections?.profile_ui || profileUi || {};
  const labels = ui?.labels || {};
  const profileKey = ui?.profile || profile || "construction";
  const handoffRows = normalizeHandoffRows(sections?.bdr_handoff, fullWorklist);
  const handoffReadyRows = handoffRows.filter((row) => row.sales_qualified && row.handoff_ready);
  const needsEnrichmentRows = handoffRows.filter((row) => row.sales_qualified && row.needs_enrichment_before_handoff);
  const followUpRows = handoffRows.filter((row) => normalizeRouteLabel(row.routing_bucket) === "Needs Review");
  const routedAwayRows = handoffRows.filter((row) => normalizeRouteLabel(row.routing_bucket) === "Routed Away");
  const routedAwayReasons = summarizeRoutedAwayReasons(routedAwayRows);
  const counts = {
    total_leads: Number(summary?.total_leads ?? handoffRows.length ?? 0),
    sales_qualified: Number(summary?.sales_qualified ?? summary?.call_now ?? 0),
    future_follow_up: Number(summary?.future_follow_up ?? 0),
    routed_away: Number(summary?.routed_away ?? 0),
    handoff_ready: Number(summary?.handoff_ready ?? summary?.territory_ready ?? 0),
    needs_enrichment_before_handoff: Number(summary?.needs_enrichment_before_handoff ?? summary?.missing_critical_context ?? 0),
    estimated_pipeline: Number(summary?.estimated_pipeline ?? 0),
    estimated_time_saved: Number(summary?.estimated_time_saved ?? summary?.time_recovered_hours ?? 0),
  };
  const handoffText = buildHandoffText({
    counts,
    handoffReadyRows,
    needsEnrichmentRows,
    followUpRows,
    routedAwayRows,
    profileUi: ui,
    batchNote,
  });

  async function handleCopyBatchNote() {
    const copied = await copyText(batchNote);
    setCopyState(copied ? "copied" : "idle");
  }

  async function handleCopyHandoffText() {
    const copied = await copyText(handoffText);
    setCopyTextState(copied ? "copied" : "idle");
  }

  return (
    <section className="artifact-panel">
      <div className="artifact-header">
        <div>
          <span className="eyebrow">Lead Handoff</span>
          <h2>Lead Handoff</h2>
          <p>Operational output for CRM handoff, sales routing, and BDR follow-up cleanup.</p>
        </div>
      </div>

      <ArtifactSection title="Batch Summary">
        <ul className="artifact-bullets">
          {buildExecutiveSummary(counts, labels).map((item) => (
            <li key={item}>{item}</li>
          ))}
        </ul>
      </ArtifactSection>

      <ArtifactSection title="Handoff-Ready Leads">
        <p className="muted">Sales-qualified leads that already include the routing detail needed for a clean sales handoff.</p>
        <HandoffTable
          rows={handoffReadyRows}
          columns={["Lead / Contact", "Company", "Score", labels.key_routing_detail || "Key Routing Detail", "Recommended Next Action", "Handoff Reason"]}
          renderCells={(row) => [
            row.lead || "Unknown Lead",
            row.company || "Unknown Company",
            row.score || "N/A",
            bestRoutingDetail(row) || `Missing ${String(labels.key_routing_detail || "key routing detail").toLowerCase()}`,
            row.next_action || "Route to sales for immediate follow-up.",
            row.handoff_reason || "Qualified opportunity with the routing details needed for sales handoff.",
          ]}
          emptyMessage="No handoff-ready leads are currently available."
        />
      </ArtifactSection>

      <ArtifactSection title="Needs Enrichment Before Handoff">
        <p className="muted">Sales-qualified leads that still need a missing detail confirmed before handoff.</p>
        <HandoffTable
          rows={needsEnrichmentRows}
          columns={["Lead / Contact", "Company", "Missing Detail", "Suggested Follow-Up Question"]}
          renderCells={(row) => [
            row.lead || "Unknown Lead",
            row.company || "Unknown Company",
            row.missing_detail || buildMissingContext(row, labels),
            row.suggested_follow_up_question || buildSuggestedFollowUpQuestion(row, profileKey),
          ]}
          emptyMessage="No sales-qualified leads are currently flagged for missing handoff detail."
        />
      </ArtifactSection>

      <ArtifactSection title="Needs Review">
        <p className="muted">Leads that need clarification before sales routing.</p>
        <HandoffTable
          rows={followUpRows}
          columns={["Lead / Contact", "Company", "Score", "Review Reason", "Suggested Follow-Up"]}
          renderCells={(row) => [
            row.lead || "Unknown Lead",
            row.company || "Unknown Company",
            row.score || "N/A",
            row.review_reason || buildReviewReason(row, profileKey, labels),
            row.suggested_follow_up || buildProfileReviewFollowUp(profileKey),
          ]}
          emptyMessage="No leads currently need review before routing."
        />
      </ArtifactSection>

      <ArtifactSection title="Routed Away Summary">
        <p>{renderRoutedAwaySummary(routedAwayReasons) || "No routed-away leads in this batch."}</p>
        <details className="raw-plan compact">
          <summary>View Routed Away Leads</summary>
          <HandoffTable
            rows={routedAwayRows}
            columns={["Lead / Contact", "Company", "Score", "Category", "Reason", "Next Action"]}
            renderCells={(row) => [
              row.lead || "Unknown Lead",
              row.company || "Unknown Company",
              row.score || "N/A",
              row.routed_away_category || "Other",
              row.review_reason || row.reason || "Kept out of the main sales queue based on routing criteria.",
              row.next_action || "Keep out of the main sales queue and document the disposition.",
            ]}
            emptyMessage="No Routed Away leads in this batch."
          />
        </details>
      </ArtifactSection>

      <ArtifactSection title="Batch Notes">
        <p className="muted">Capture CRM cleanup notes and handoff context for this batch.</p>
        <ul className="artifact-bullets">
          {(sections.routing_notes || []).slice(0, 3).map((item) => (
            <li key={item}>{item}</li>
          ))}
        </ul>
        <div className="note-editor">
          <div className="note-toolbar">
            <span className="muted">Saved locally for this profile and batch signature in this browser.</span>
            <button className="inline-action" type="button" onClick={handleCopyBatchNote} disabled={!batchNote.trim()}>
              {copyState === "copied" ? "Copied" : "Copy Batch Notes"}
            </button>
          </div>
          <label className="note-field">
            <span>CRM Cleanup Notes</span>
            <textarea
              className="note-textarea"
              value={batchNote}
              onChange={(event) => setBatchNote(event.target.value)}
              placeholder="Capture batch-level cleanup items, routing reminders, and CRM handoff notes."
              rows={6}
            />
          </label>
        </div>
      </ArtifactSection>

      <ArtifactSection title="Copy Handoff Text">
        <p className="muted">Copy this summary into CRM, email, or chat.</p>
        <div className="note-toolbar">
          <span className="muted">Generated from current handoff counts and routing queues.</span>
          <button className="inline-action" type="button" onClick={handleCopyHandoffText} disabled={!handoffText.trim()}>
            {copyTextState === "copied" ? "Copied" : "Copy Handoff Text"}
          </button>
        </div>
        <pre className="handoff-copy-block">{handoffText}</pre>
      </ArtifactSection>
    </section>
  );
}

function ArtifactSection({ title, children }) {
  return (
    <section className="artifact-section">
      <h2>{title}</h2>
      {children}
    </section>
  );
}

function HandoffTable({ rows, columns, renderCells, emptyMessage }) {
  if (!rows?.length) {
    return <p className="muted">{emptyMessage || "No leads in this handoff."}</p>;
  }

  return (
    <div className="worklist-table-wrap compact-table-wrap">
      <table className="worklist-table compact-table">
        <thead>
          <tr>
            {(columns || []).map((column) => (
              <th key={column}>{column}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, index) => (
            <tr key={`${row.lead}-${index}`}>
              {renderCells(row).map((cell, cellIndex) => (
                <td key={`${row.lead}-${index}-${cellIndex}`}>{cell}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function bestRoutingDetail(row) {
  const candidates = [
    row.key_routing_detail,
    row.key_routing_detail_display,
    row.project_location,
    row.project_address,
    row.address,
    row.location,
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

function normalizeHandoffRows(sectionRows, fullWorklist) {
  if (Array.isArray(sectionRows) && sectionRows.length) {
    return sectionRows.map((row) => ({
      ...row,
      sales_qualified: Boolean(row.sales_qualified),
      handoff_ready: Boolean(row.handoff_ready),
      needs_enrichment_before_handoff: Boolean(row.needs_enrichment_before_handoff),
    }));
  }
  if (!Array.isArray(fullWorklist) || !fullWorklist.length) {
    return [];
  }
  return fullWorklist.map((lead) => ({
    lead: lead.name || lead.email || "Unknown Lead",
    company: lead.company || lead.company_name || "Unknown Company",
    score: lead.score_label || lead.score || lead.lead_score || "N/A",
    routing_bucket: normalizeRouteLabel(lead.route_label || lead.operator_path || "Unassigned"),
    key_routing_detail:
      lead.key_routing_detail_display ||
      lead.project_location_display ||
      lead.project_location ||
      lead.project_address ||
      lead.address ||
      lead.location ||
      "",
    next_action: lead.handoff_ready_flag
      ? "Route to sales for immediate follow-up."
      : lead.sales_qualified_flag
        ? "Confirm the missing handoff detail, then route to sales."
        : buildProfileReviewFollowUp(lead.profile || "construction"),
    missing_context: lead.missing_handoff_fields_display || lead.missing_context || lead.missing_fields || lead.qualification_gap || "",
    why_context: "",
    handoff_reason: buildHandoffReason(lead, lead.profile || "construction"),
    review_reason: buildReviewReason(lead, lead.profile || "construction"),
    suggested_follow_up: buildProfileReviewFollowUp(lead.profile || "construction"),
    suggested_follow_up_question: buildSuggestedFollowUpQuestion(lead, lead.profile || "construction"),
    missing_detail: lead.missing_handoff_fields_display || lead.missing_context || lead.missing_fields || lead.qualification_gap || "",
    sales_qualified: Boolean(lead.sales_qualified_flag || normalizeRouteLabel(lead.route_label || lead.operator_path || "Unassigned") === "Route to Sales"),
    handoff_ready: Boolean(lead.handoff_ready_flag),
    needs_enrichment_before_handoff: Boolean(lead.needs_enrichment_before_handoff_flag),
    routed_away_category: buildRoutedAwayCategory(lead),
    reason: lead.reason || lead.route_reason || "",
  }));
}

function buildExecutiveSummary(counts, labels = {}) {
  return [
    `Reviewed ${counts.total_leads} inbound leads.`,
    `${counts.sales_qualified} ${labels.sales_qualified || "sales-qualified leads"} met the sales threshold.`,
    `${counts.handoff_ready} ${labels.handoff_ready || "handoff-ready leads"} include the required routing detail.`,
    `${counts.future_follow_up} leads need review before routing.`,
    `${counts.routed_away} were kept out of the main sales queue.`,
    `${counts.needs_enrichment_before_handoff} ${labels.needs_enrichment || "needs enrichment before handoff"}.`,
  ];
}

function summarizeRoutedAwayReasons(rows) {
  const counts = new Map([
    ["Support Redirect", 0],
    ["No Action", 0],
    ["Low Fit", 0],
    ["Disqualified", 0],
    ["Out of Geography", 0],
    ["Other", 0],
  ]);
  for (const row of rows || []) {
    const reason = String(row.routed_away_category || buildRoutedAwayCategory(row) || "Other").trim();
    counts.set(reason, (counts.get(reason) || 0) + 1);
  }
  return [...counts.entries()]
    .map(([label, count]) => ({ label, count }))
    .filter((item) => item.count > 0);
}

function buildMissingContext(row, labels = {}) {
  const explicit = String(row.missing_context || "").trim();
  if (explicit && explicit.toLowerCase() !== "nan") {
    return explicit;
  }
  if (!bestRoutingDetail(row)) {
    return `Missing ${String(labels.key_routing_detail || "key routing detail").toLowerCase()}; confirm the routing detail and the rest of the handoff context.`;
  }
  return "Confirm the missing handoff fields before routing.";
}

function buildHandoffText({ counts, handoffReadyRows, needsEnrichmentRows, followUpRows, routedAwayRows, profileUi, batchNote }) {
  const labels = profileUi?.labels || {};
  const profileKey = profileUi?.profile || "construction";
  const lines = [
    "Lead Handoff Summary",
    "",
    `Batch reviewed: ${counts.total_leads} inbound leads`,
    `Sales-qualified: ${counts.sales_qualified}`,
    `Handoff-ready: ${counts.handoff_ready}`,
    `Needs enrichment before handoff: ${counts.needs_enrichment_before_handoff}`,
    `Needs review: ${counts.future_follow_up}`,
    `Routed away: ${counts.routed_away}`,
    `Pipeline surfaced: ${formatCurrency(counts.estimated_pipeline)}`,
    `Sorting time saved: ${formatHours(counts.estimated_time_saved)}`,
    "",
    "Top handoff-ready leads:",
    ...formatQueueRows(handoffReadyRows, "Route to sales for immediate follow-up.", labels, { mode: "handoff" }),
    "",
    "Needs enrichment before handoff:",
    ...formatQueueRows(needsEnrichmentRows, "Confirm the missing handoff detail, then route to sales.", labels, { mode: "enrichment", profileKey }),
    "",
    "Needs review:",
    `${followUpRows.length} leads need clarification around ${buildReviewTopics(profileKey)}.`,
    "",
    `Routed away: ${routedAwayRows.length}`,
  ];

  const trimmedNote = String(batchNote || "").trim();
  if (trimmedNote) {
    lines.push("", "Batch Notes:", trimmedNote);
  }
  return lines.join("\n");
}

function formatQueueRows(rows, fallbackNext, labels = {}, options = {}) {
  const { mode = "handoff", profileKey = "construction" } = options;
  if (!rows?.length) {
    return ["None."];
  }
  return rows.slice(0, 5).map((row, index) => {
    const detail = bestRoutingDetail(row) || `Missing ${String(labels.key_routing_detail || "key routing detail").toLowerCase()}`;
    const next = String(row.next_action || fallbackNext).trim();
    const intro = `${index + 1}. ${row.lead || "Unknown Lead"} - ${row.company || "Unknown Company"} - Score ${row.score || "N/A"}`;
    if (mode === "enrichment") {
      return `${intro}\n   Missing detail: ${row.missing_detail || buildMissingContext(row, labels)}\n   Suggested question: ${row.suggested_follow_up_question || buildSuggestedFollowUpQuestion(row, profileKey)}`;
    }
    return `${intro}\n   Reason: ${row.handoff_reason || "Qualified opportunity with the routing details needed for sales handoff."}\n   Next action: ${next}\n   ${labels.key_routing_detail || "Key Routing Detail"}: ${detail}`;
  });
}

function renderRoutedAwaySummary(items) {
  if (!items?.length) return "";
  return items.map((item) => `${item.label}: ${item.count}`).join(" | ");
}

function buildHandoffReason(row, profileKey) {
  const existing = cleanText(row.handoff_reason || row.why_context);
  if (existing) return existing;
  const base = cleanText(row.project_description || row.context || row.why || row.reason) || (profileKey === "saas" ? "Qualified SaaS inquiry" : "Qualified project inquiry");
  if (profileKey === "saas") {
    return `${base}. Use case, buying context, and sales handoff detail captured.`;
  }
  return `${base}. Project context and routing detail captured for handoff.`;
}

function buildReviewReason(row, profileKey, labels = {}) {
  const existing = cleanText(row.review_reason || row.missing_context);
  if (existing) {
    return existing.startsWith("Needs clarification") ? existing : `Needs clarification on ${existing.toLowerCase()} before sales routing.`;
  }
  if (profileKey === "saas") {
    return "Needs clarification on use case, buying timeline, current stack, decision role, or demo/pricing urgency.";
  }
  return `Needs clarification on ${String(labels.key_routing_detail || "project location").toLowerCase()}, scope, product/system need, timeline, or quote urgency.`;
}

function buildProfileReviewFollowUp(profileKey) {
  if (profileKey === "saas") {
    return "BDR should clarify use case, buying timeline, current stack, decision role, or demo/pricing urgency.";
  }
  return "BDR should clarify project location, scope, product/system need, timeline, or quote urgency.";
}

function buildSuggestedFollowUpQuestion(row, profileKey) {
  const missing = cleanText(row.missing_detail || row.missing_context);
  if (profileKey === "saas") {
    if (missing.includes("Buying Timeline")) {
      return "Can you confirm the buying timeline and who will be involved in the evaluation?";
    }
    if (missing.includes("Decision Role")) {
      return "Can you confirm who will be involved in the evaluation and final decision?";
    }
    if (missing.includes("Pricing / Demo Intent")) {
      return "Can you confirm whether the buyer is asking for a demo, pricing, or both?";
    }
    return "Can you confirm the primary use case, buying timeline, and who will be involved in the evaluation?";
  }
  if (missing.includes("Project Location")) {
    return "Can you confirm the project address or city/state so we can route this to the correct sales rep?";
  }
  if (missing.includes("Project Scope")) {
    return "Can you confirm the project scope so sales knows what type of job and surface area is involved?";
  }
  if (missing.includes("Product / System Need")) {
    return "Can you confirm the product or system need so we can route this to the right specialist?";
  }
  if (missing.includes("Timeline")) {
    return "Can you confirm the project timing and when the team needs pricing or product guidance?";
  }
  return "Can you confirm the project location, scope, product/system need, and timing so we can route this correctly?";
}

function buildRoutedAwayCategory(row) {
  const existing = cleanText(row.routed_away_category);
  if (existing) return existing;
  const reason = cleanText(row.reason || row.route_reason || row.recommended_route || row.lead_category);
  const lower = reason.toLowerCase();
  if (lower.includes("support")) return "Support Redirect";
  if (lower.includes("no sales") || lower.includes("no action")) return "No Action";
  if (lower.includes("disqual")) return "Disqualified";
  if (lower.includes("out of region") || lower.includes("out of geography")) return "Out of Geography";
  if (lower.includes("low")) return "Low Fit";
  return "Other";
}

function buildReviewTopics(profileKey) {
  if (profileKey === "saas") {
    return "use case, buying timeline, decision role, current stack, or demo/pricing urgency";
  }
  return "project location, scope, product/system need, timeline, or quote urgency";
}

function cleanText(value) {
  if (value === null || value === undefined) return "";
  const text = String(value).trim();
  if (!text || ["null", "undefined", "nan"].includes(text.toLowerCase())) {
    return "";
  }
  return text;
}

function formatCurrency(value) {
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    maximumFractionDigits: 0,
  }).format(Number(value || 0));
}

function formatHours(value) {
  return `${Number(value || 0).toFixed(1)} hrs`;
}
