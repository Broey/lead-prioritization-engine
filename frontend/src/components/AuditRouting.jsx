import { normalizeRouteLabel } from "../utils/terminology.js";

export default function AuditRouting({ data, profileUi }) {
  const summary = data?.summary;
  const labels = profileUi?.labels || {};
  const copy = profileUi?.copy || {};
  const totalLeads = Number(summary?.total_leads ?? 0);
  const sourceQuality = buildSourceQualityRows(data?.full_worklist || []);
  const impactCards = [
    { label: "Leads Triaged", value: formatCount(totalLeads) },
    { label: labels.sales_qualified || "Sales-qualified leads", value: formatCount(summary?.sales_qualified ?? summary?.call_now) },
    { label: labels.handoff_ready || "Handoff-ready leads", value: formatCount(summary?.handoff_ready ?? summary?.territory_ready) },
    { label: labels.needs_enrichment || "Needs enrichment before handoff", value: formatCount(summary?.needs_enrichment_before_handoff ?? summary?.missing_critical_context) },
    { label: "Needs Review", value: formatCount(summary?.future_follow_up) },
    { label: "Filtered Out", value: formatCount(summary?.routed_away) },
    { label: "Pipeline Surfaced", value: currency(summary?.estimated_pipeline) },
    { label: "Sorting Time Saved", value: `${decimal(summary?.estimated_time_saved)} hrs` },
  ];
  const qualityMetrics = [
    { label: labels.handoff_ready || "Handoff-ready leads", value: summary?.handoff_ready ?? summary?.territory_ready, highlight: true },
    { label: labels.key_routing_detail_captured || "Key Routing Detail Captured", value: summary?.key_routing_detail_captured ?? summary?.project_location_captured },
    { label: labels.context_captured || "Context Captured", value: summary?.project_context_captured },
    { label: labels.intent_captured || "Pricing / Demo Intent", value: summary?.quote_pricing_intent },
    { label: labels.technical_review || "Technical Review Needed", value: summary?.technical_review_needed },
    { label: labels.needs_enrichment || "Needs enrichment before handoff", value: summary?.needs_enrichment_before_handoff ?? summary?.missing_critical_context, tone: "risk" },
  ];
  const contextRiskMessage = buildContextRiskMessage(summary, profileUi);

  return (
    <section className="audit-panel">
      <div className="audit-intro">
        <span className="eyebrow">Impact Summary</span>
        <h2>Impact Summary</h2>
        <p>Shows how much manual sorting work the tool handled.</p>
        <p>{buildImpactNarrative(summary)}</p>
      </div>

      <div className="impact-grid">
        {impactCards.map((card) => (
          <div className="impact-card" key={card.label}>
            <span>{card.label}</span>
            <strong>{card.value}</strong>
          </div>
        ))}
      </div>

      <div className="audit-grid">
        <div className="audit-card">
          <h2>Routing Results</h2>
          <p className="audit-copy">Shows where the scored leads went.</p>
          <div className="bar-stack">
            {(data?.routing_distribution || []).map((item) => (
              <div className="bar-row" key={item.label}>
                <span>{item.label}</span>
                <div className="bar-rail">
                  <div
                    className="bar-fill"
                    style={{ width: `${barWidth(item.count, data?.routing_distribution || [])}%` }}
                  />
                </div>
                <strong>{item.count}</strong>
              </div>
            ))}
          </div>
        </div>

        <div className="audit-card">
          <h2>{copy.handoff_title || "Handoff Ready"}</h2>
          <p className="audit-copy">{copy.handoff_description || "Shows how many sales-qualified leads have enough detail for handoff."}</p>
          <p className="audit-copy">{copy.handoff_definition || "Handoff Ready means the lead met the sales threshold and includes the profile-specific routing details."}</p>
          <dl className="quality-list">
            {qualityMetrics.map((metric) => (
              <div className={metric.tone === "risk" ? "risk" : ""} key={metric.label}>
                <dt>{metric.label}</dt>
                <dd>
                  <strong>{formatCount(metric.value)}</strong>
                  <span>{percentOf(metric.value, totalLeads)}</span>
                </dd>
              </div>
            ))}
          </dl>
        </div>
      </div>

      <div className="audit-grid secondary">
        <div className="audit-card">
          <h2>Needs Enrichment Before Handoff</h2>
          <p className="audit-copy">Shows sales-qualified leads that still need required handoff details before routing.</p>
          <p className="risk-callout">{contextRiskMessage}</p>
        </div>
        <div className="audit-card">
          <h2>Batch Check</h2>
          <p className="audit-copy">Confirms the lead counts add up.</p>
          <p className="audit-copy">
            {formatCount(totalLeads)} leads analyzed = {formatCount(summary?.sales_qualified ?? summary?.call_now)} {labels.sales_qualified || "Sales-qualified leads"} + {formatCount(summary?.future_follow_up)} Needs Review +{" "}
            {formatCount(summary?.routed_away)} Routed Away.
          </p>
        </div>
      </div>

      <div className="audit-card" style={{ marginTop: "16px" }}>
        <h2>Source Quality Analysis</h2>
        <p className="audit-copy">
          Shows which sources produced sales-qualified leads, review-needed leads, and filtered-out requests.
        </p>
        <p className="audit-copy">
          {copy.source_quality || "Use this to see which campaigns are producing real opportunities and which ones are creating cleanup work."}
        </p>
        {sourceQuality.hasSourceData ? (
          <div className="worklist-table-wrap">
            <table className="worklist-table compact-table">
              <thead>
                <tr>
                  <th>Source / Campaign</th>
                  <th>Total</th>
                  <th>{labels.sales_qualified || "Sales-qualified leads"}</th>
                  <th>Needs Review</th>
                  <th>Routed Away</th>
                  <th>Pipeline</th>
                  <th>Handoff Gaps</th>
                  <th>Signal</th>
                </tr>
              </thead>
              <tbody>
                {sourceQuality.rows.map((row) => (
                  <tr key={row.name}>
                    <td>{row.name}</td>
                    <td>{formatCount(row.total)}</td>
                    <td>{formatCount(row.routeToSales)}</td>
                    <td>{formatCount(row.needsReview)}</td>
                    <td>{formatCount(row.routedAway)}</td>
                    <td>{row.pipelineDisplay}</td>
                    <td>{row.missingInfoDisplay}</td>
                    <td>{row.signal}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <p className="audit-copy">
            Add lead source, campaign, channel, form, or landing page columns to see source quality.
          </p>
        )}
      </div>

      <details className="audit-collapse">
        <summary>Full worklist</summary>
        <div className="worklist-table-wrap">
          <table className="worklist-table">
            <thead>
              <tr>
                <th>Lead</th>
                <th>Company</th>
                <th>Title</th>
                <th>Score</th>
                <th>Route</th>
                <th>Reason</th>
              </tr>
            </thead>
            <tbody>
              {(data?.full_worklist || []).map((lead) => (
                <tr key={`${lead.id}-${lead.rank}`}>
                  <td>{lead.name}</td>
                  <td>{lead.company}</td>
                  <td>{lead.title}</td>
                  <td>{lead.score_label}</td>
                  <td>{normalizeRouteLabel(lead.route_label)}</td>
                  <td>{lead.reasoning}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </details>

      <details className="audit-collapse">
        <summary>Assumptions</summary>
        <pre>{JSON.stringify(data?.assumptions || {}, null, 2)}</pre>
      </details>
    </section>
  );
}

const SOURCE_FIELDS = ["lead_source", "source", "channel", "original_source", "utm_source", "platform"];
const CAMPAIGN_FIELDS = ["campaign", "campaign_name", "utm_campaign", "ad_campaign"];
const FORM_FIELDS = ["form_name", "cta"];
const LANDING_FIELDS = ["landing_page", "page_url"];
const PIPELINE_FIELDS = ["allocated_pipeline_value", "estimated_pipeline", "estimated_deal_value", "deal_value", "pipeline_value", "opportunity_value"];
const MISSING_FIELDS = [
  "needs_enrichment_before_handoff_flag",
  "needs_enrichment_before_handoff",
  "missing_critical_context_flag",
  "missing_critical_context",
  "missing_key_info",
  "missing_info",
];

function buildSourceQualityRows(worklist) {
  if (!worklist.length) {
    return { hasSourceData: false, rows: [] };
  }

  const groups = new Map();
  let hasSourceData = false;

  for (const lead of worklist) {
    const campaign = firstMeaningful(lead, CAMPAIGN_FIELDS);
    const source = firstMeaningful(lead, SOURCE_FIELDS);
    const formName = firstMeaningful(lead, FORM_FIELDS);
    const landing = firstMeaningful(lead, LANDING_FIELDS);

    const groupLabel = campaign || source || formName || landing || "Unknown Source";
    if (campaign || source || formName || landing) hasSourceData = true;

    if (!groups.has(groupLabel)) {
      groups.set(groupLabel, {
        name: groupLabel,
        total: 0,
        routeToSales: 0,
        needsReview: 0,
        routedAway: 0,
        pipeline: null,
        missingInfo: null,
      });
    }

    const bucket = groups.get(groupLabel);
    bucket.total += 1;

    const route = normalizeRouteLabel(lead?.route_label);
    if (route === "Route to Sales") bucket.routeToSales += 1;
    else if (route === "Needs Review") bucket.needsReview += 1;
    else if (route === "Routed Away") bucket.routedAway += 1;

    const pipelineValue = firstNumeric(lead, PIPELINE_FIELDS);
    if (pipelineValue !== null) {
      bucket.pipeline = (bucket.pipeline || 0) + pipelineValue;
    }

    const missingFlag = firstBoolean(lead, MISSING_FIELDS);
    if (missingFlag !== null) {
      bucket.missingInfo = (bucket.missingInfo || 0) + (missingFlag ? 1 : 0);
    }
  }

  const rows = Array.from(groups.values())
    .sort((a, b) => b.total - a.total || b.routeToSales - a.routeToSales || a.name.localeCompare(b.name))
    .slice(0, 5)
    .map((row) => {
      const resolvedRoutedAway = Math.max(0, row.total - row.routeToSales - row.needsReview);
      const salesRate = row.total ? row.routeToSales / row.total : 0;
      const lowQualityRate = row.total ? resolvedRoutedAway / row.total : 0;
      const reviewLoadRate = row.total ? row.needsReview / row.total : 0;
      const missingRate = row.total && row.missingInfo !== null ? row.missingInfo / row.total : 0;
      return {
        ...row,
        routedAway: resolvedRoutedAway,
        pipelineDisplay: row.pipeline === null ? "—" : currency(row.pipeline),
        missingInfoDisplay: row.missingInfo === null ? "—" : formatCount(row.missingInfo),
        signal: qualitySignal({ salesRate, lowQualityRate, reviewLoadRate, missingRate }),
      };
    });

  return { hasSourceData, rows };
}

function qualitySignal({ salesRate, lowQualityRate, reviewLoadRate, missingRate }) {
  if (salesRate >= 0.4) return "Strong source";
  if (lowQualityRate > 0.5) return "Low-quality source";
  if (reviewLoadRate >= 0.45 || missingRate >= 0.35) return "Needs cleaner intake";
  return "Mixed source";
}

function firstMeaningful(record, keys) {
  for (const key of keys) {
    const value = record?.[key];
    if (value === null || value === undefined) continue;
    const text = `${value}`.trim();
    if (text && !["nan", "none", "null", "n/a", "na", "undefined"].includes(text.toLowerCase())) {
      return text;
    }
  }
  return "";
}

function firstNumeric(record, keys) {
  for (const key of keys) {
    const value = record?.[key];
    if (value === null || value === undefined || value === "") continue;
    const parsed = Number(value);
    if (!Number.isNaN(parsed)) return parsed;
  }
  return null;
}

function firstBoolean(record, keys) {
  for (const key of keys) {
    const value = record?.[key];
    if (value === null || value === undefined || value === "") continue;
    if (typeof value === "boolean") return value;
    if (typeof value === "number") return value > 0;
    const text = `${value}`.trim().toLowerCase();
    if (["true", "1", "yes", "y"].includes(text)) return true;
    if (["false", "0", "no", "n"].includes(text)) return false;
  }
  return null;
}

function barWidth(count, items) {
  const max = Math.max(1, ...items.map((item) => item.count));
  return Math.max(7, (count / max) * 100);
}

function currency(value) {
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    maximumFractionDigits: 0,
  }).format(value || 0);
}

function percentOf(value, total) {
  if (!total) return "0.0%";
  return `${Number(((value || 0) / total) * 100).toFixed(1)}%`;
}

function decimal(value) {
  return Number(value || 0).toFixed(1);
}

function formatCount(value) {
  return new Intl.NumberFormat("en-US").format(Number(value || 0));
}

function buildImpactNarrative(summary) {
  const totalLeads = Number(summary?.total_leads ?? 0);
  const callNow = Number(summary?.sales_qualified ?? summary?.call_now ?? 0);
  const followUp = Number(summary?.future_follow_up ?? 0);
  const routedAway = Number(summary?.routed_away ?? 0);
  const pipeline = currency(summary?.estimated_pipeline);
  const timeSaved = decimal(summary?.estimated_time_saved ?? summary?.time_recovered_hours);

  return `From ${formatCount(totalLeads)} inbound leads, the engine found ${formatCount(callNow)} sales-qualified opportunities, moved ${formatCount(followUp)} into review, kept ${formatCount(routedAway)} out of the main sales queue, surfaced ${pipeline} in potential pipeline, and saved about ${timeSaved} hours of manual sorting time.`;
}

function buildContextRiskMessage(summary, profileUi) {
  const labels = profileUi?.labels || {};
  const copy = profileUi?.copy || {};
  const missingCritical = Number(summary?.needs_enrichment_before_handoff ?? summary?.missing_critical_context ?? 0);
  const detailLabel = labels.key_routing_detail || "Key Routing Detail";
  const detailCaptured = Number(summary?.key_routing_detail_captured ?? summary?.project_location_captured ?? 0);
  const salesQualified = Number(summary?.sales_qualified ?? summary?.call_now ?? 0);
  const detailGap = Math.max(0, salesQualified - detailCaptured);
  const contextGap = Math.max(0, Number(summary?.total_leads ?? 0) - Number(summary?.project_context_captured ?? 0));

  if (missingCritical <= 0) {
    return "No sales-qualified leads are currently flagged for missing handoff detail.";
  }

  const profileSpecificNote = copy.missing_info
    ? ` ${copy.missing_info}`
    : "";

  if (detailGap > contextGap && detailGap > 0) {
    return `${formatCount(missingCritical)} sales-qualified leads need enrichment before handoff. ${detailLabel} is the biggest gap.${profileSpecificNote}`;
  }

  if (contextGap > 0) {
    return `${formatCount(missingCritical)} sales-qualified leads need enrichment before handoff. ${labels.context_label || "Lead context"} is the biggest gap.${profileSpecificNote}`;
  }

  return `${formatCount(missingCritical)} sales-qualified leads need enrichment before handoff.${profileSpecificNote}`;
}
