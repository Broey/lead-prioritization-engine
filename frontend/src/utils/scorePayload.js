const SUMMARY_FIELD_ALIASES = {
  total_leads: ["total_leads", "totalLeads"],
  sales_qualified: ["sales_qualified", "salesQualified", "call_now", "callNow"],
  call_now: ["call_now", "callNow"],
  future_follow_up: ["future_follow_up", "futureFollowUp", "needs_follow_up", "needsFollowUp"],
  routed_away: ["routed_away", "routedAway"],
  estimated_pipeline: ["estimated_pipeline", "estimatedPipeline", "pipeline_surfaced", "pipelineSurfaced"],
  estimated_time_saved: ["estimated_time_saved", "estimatedTimeSaved", "time_recovered_hours", "timeRecoveredHours"],
  time_recovered_hours: ["time_recovered_hours", "timeRecoveredHours", "estimated_time_saved", "estimatedTimeSaved"],
  weekly_time_recovered_hours: ["weekly_time_recovered_hours", "weeklyTimeRecoveredHours"],
  handoff_ready: ["handoff_ready", "handoffReady", "territory_ready", "territoryReady"],
  territory_ready: ["territory_ready", "territoryReady", "handoff_ready", "handoffReady"],
  needs_enrichment_before_handoff: ["needs_enrichment_before_handoff", "needsEnrichmentBeforeHandoff", "missing_critical_context", "missingCriticalContext"],
  missing_critical_context: ["missing_critical_context", "missingCriticalContext"],
  project_location_captured: ["project_location_captured", "projectLocationCaptured"],
  key_routing_detail_captured: ["key_routing_detail_captured", "keyRoutingDetailCaptured", "project_location_captured", "projectLocationCaptured"],
  project_context_captured: ["project_context_captured", "projectContextCaptured"],
  quote_pricing_intent: ["quote_pricing_intent", "quotePricingIntent"],
  technical_review_needed: ["technical_review_needed", "technicalReviewNeeded"],
  missing_context_count: ["missing_context_count", "missingContextCount"],
  missing_context_percent: ["missing_context_percent", "missingContextPercent"],
};

const SUMMARY_CONTAINER_KEYS = [
  "summary",
  "batch_summary",
  "batchSummary",
  "audit_summary",
  "auditSummary",
  "quality_metrics",
  "qualityMetrics",
];

const DIRECT_ARRAY_ALIASES = {
  routing_distribution: ["routing_distribution", "routingDistribution"],
  call_now: ["call_now", "callNow"],
  future_follow_up: ["future_follow_up", "futureFollowUp", "needs_follow_up", "needsFollowUp"],
  routed_away: ["routed_away", "routedAway"],
  full_worklist: ["full_worklist", "fullWorklist"],
};

export function normalizeScorePayload(payload) {
  if (!payload || typeof payload !== "object") return payload;

  const summarySources = [
    payload.summary,
    ...SUMMARY_CONTAINER_KEYS.map((key) => payload[key]),
    payload.metrics,
    payload,
  ].filter(Boolean);

  const summary = { ...(payload.summary || {}) };
  for (const [targetKey, aliases] of Object.entries(SUMMARY_FIELD_ALIASES)) {
    const value = firstDefined(summarySources, aliases);
    if (value !== undefined) {
      summary[targetKey] = coerceMetricValue(value);
    }
  }

  return {
    ...payload,
    summary,
    routing_distribution: firstDefined([payload], DIRECT_ARRAY_ALIASES.routing_distribution) || [],
    call_now: firstDefined([payload], DIRECT_ARRAY_ALIASES.call_now) || [],
    future_follow_up: firstDefined([payload], DIRECT_ARRAY_ALIASES.future_follow_up) || [],
    routed_away: firstDefined([payload], DIRECT_ARRAY_ALIASES.routed_away) || [],
    full_worklist: firstDefined([payload], DIRECT_ARRAY_ALIASES.full_worklist) || [],
  };
}

function firstDefined(objects, aliases) {
  for (const source of objects) {
    if (!source || typeof source !== "object") continue;
    for (const key of aliases) {
      if (source[key] !== undefined && source[key] !== null) {
        return source[key];
      }
    }
  }
  return undefined;
}

function coerceMetricValue(value) {
  if (typeof value === "string") {
    const trimmed = value.trim();
    if (trimmed !== "" && !Number.isNaN(Number(trimmed))) {
      return Number(trimmed);
    }
  }
  return value;
}
