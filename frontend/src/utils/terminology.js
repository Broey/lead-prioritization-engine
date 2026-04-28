export function normalizeRouteLabel(label) {
  const text = `${label ?? ""}`.trim().toLowerCase();

  if (
    text === "call now" ||
    text === "sales ready" ||
    text === "high / sales ready" ||
    text === "sales"
  ) {
    return "Route to Sales";
  }

  if (
    text === "needs follow-up" ||
    text === "future follow-up" ||
    text === "bdr follow-up" ||
    text === "medium / bdr pre-qualify" ||
    text === "bdr" ||
    text === "future" ||
    text === "needs clarification"
  ) {
    return "Needs Review";
  }

  if (
    text === "routed away" ||
    text === "support redirect" ||
    text === "support / technical / customer service" ||
    text === "low / fail" ||
    text === "low fit" ||
    text === "low / unqualified" ||
    text === "fail / spam or out of region" ||
    text === "no sales action" ||
    text === "no action" ||
    text === "disqualify" ||
    text === "not opportunity" ||
    text === "support route"
  ) {
    return "Routed Away";
  }

  return label || "Unassigned";
}
