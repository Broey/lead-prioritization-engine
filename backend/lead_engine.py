from __future__ import annotations

import base64
from io import BytesIO
from pathlib import Path
from typing import Any

import pandas as pd

from configs import PROFILE_CONFIGS
from lead_quality_analyzer import analyze_row, ensure_columns, extract_project_location


REQUIRED_COLUMNS = [
    "first_name",
    "last_name",
    "email",
    "company_name",
    "job_title",
    "country",
    "phone_number",
    "project_intent_flag",
    "project_description",
    "inquiry_type",
]

DEMO_FILES = {
    "construction": Path("demo_leads.csv"),
    "saas": Path("demo_leads_saas.csv"),
}

LOW_CONTEXT_PHRASES = [
    "no context",
    "no details",
    "no details provided",
    "just looking",
    "just looking for information",
    "looking at options",
    "need help",
    "help",
    "general inquiry",
    "test",
    "n/a",
    "",
]

LOCATION_FIELDS = (
    "project_location_display",
    "project_location",
    "project_address",
    "address",
    "jobsite_address",
    "location",
)

PROJECT_CONTEXT_FIELDS = (
    "project_description",
    "project_context",
    "project_scope",
    "application",
    "request_details",
    "inquiry_reason",
)

TIMELINE_FIELDS = ("opportunity_timing", "timeline", "urgency", "timeframe")
SIZE_VALUE_FIELDS = ("project_size", "project_value", "budget", "sqft", "estimated_value")
PRODUCT_APPLICATION_FIELDS = ("product", "product_interest", "application", "inquiry_type")
ROLE_FIELDS = ("job_title", "contact_role", "role")
CONTACT_FIELDS = ("email", "phone_number", "phone")
USE_CASE_FIELDS = ("use_case", "pain_point", "current_stack", "company_size", "project_description")
CURRENT_STACK_FIELDS = ("current_stack", "existing_solution", "crm", "crm_platform", "tech_stack")
COMPANY_SIZE_FIELDS = ("company_size", "employee_count", "team_size", "seat_count")

QUOTE_PRICING_KEYWORDS = (
    "quote",
    "pricing",
    "price",
    "bid",
    "estimate",
    "proposal",
    "budget",
    "cost",
    "purchase",
    "buy",
)

TECHNICAL_REVIEW_KEYWORDS = (
    "technical",
    "spec",
    "specification",
    "installation",
    "warranty",
    "compatibility",
    "application guidance",
    "application support",
    "product question",
    "engineering",
    "submittal",
)

TIMELINE_SIGNAL_KEYWORDS = (
    "urgent",
    "asap",
    "immediate",
    "this month",
    "this quarter",
    "next quarter",
    "before quarter start",
    "before contract renewal",
    "rollout date",
    "rollout",
    "renewal",
    "future",
    "planning",
    "later this year",
)

SAAS_USE_CASE_KEYWORDS = (
    "crm integration",
    "security review",
    "implementation",
    "rollout",
    "vendor",
    "replace current tool",
    "marketing team",
    "sales team",
    "procurement",
    "contract",
)

ROUTE_DISPLAY = {
    "Sales": "Call Now",
    "BDR": "Needs Follow-Up",
    "Support / Technical / Customer Service": "Routed Away",
    "No Sales Action": "Routed Away",
    "Disqualify": "Routed Away",
}

TOP_LEVEL_BUCKETS = ("Call Now", "Needs Follow-Up", "Routed Away")

TOP_LEVEL_LABEL_MAP = {
    "call now": "Call Now",
    "sales ready": "Call Now",
    "high / sales ready": "Call Now",
    "sales": "Call Now",
    "needs follow-up": "Needs Follow-Up",
    "future follow-up": "Needs Follow-Up",
    "bdr follow-up": "Needs Follow-Up",
    "medium / bdr pre-qualify": "Needs Follow-Up",
    "bdr": "Needs Follow-Up",
    "future": "Needs Follow-Up",
    "needs clarification": "Needs Follow-Up",
    "routed away": "Routed Away",
    "support redirect": "Routed Away",
    "support / technical / customer service": "Routed Away",
    "low / fail": "Routed Away",
    "low fit": "Routed Away",
    "low / unqualified": "Routed Away",
    "fail / spam or out of region": "Routed Away",
    "no sales action": "Routed Away",
    "no action": "Routed Away",
    "disqualify": "Routed Away",
    "not opportunity": "Routed Away",
    "support route": "Routed Away",
}


def validate_profile(profile: str) -> str:
    if profile not in PROFILE_CONFIGS:
        valid = ", ".join(sorted(PROFILE_CONFIGS))
        raise ValueError(f"Unsupported profile '{profile}'. Valid profiles: {valid}.")
    return profile


def read_uploaded_bytes(filename: str, file_bytes: bytes) -> pd.DataFrame:
    file_obj = BytesIO(file_bytes)
    lowered = filename.lower()

    if lowered.endswith(".csv"):
        return pd.read_csv(file_obj)
    if lowered.endswith(".xlsx"):
        return pd.read_excel(file_obj)

    raise ValueError("Unsupported file format. Please upload a CSV or XLSX file.")


def load_demo_data(profile: str) -> pd.DataFrame:
    validate_profile(profile)
    demo_path = DEMO_FILES[profile]
    if not demo_path.exists():
        raise FileNotFoundError(f"Demo file not found: {demo_path}")
    return pd.read_csv(demo_path)


def score_leads(df: pd.DataFrame, profile: str) -> pd.DataFrame:
    validate_profile(profile)
    config = PROFILE_CONFIGS[profile]
    prepared_df = ensure_columns(df.copy(), REQUIRED_COLUMNS)
    return prepared_df.apply(lambda row: analyze_row(row, config), axis=1)


def calculate_pipeline(profile: str, opportunities: int, **pipeline_values: Any) -> float:
    config = PROFILE_CONFIGS[profile]
    pipeline_model = config.get("pipeline_model")
    pipeline_inputs = config.get("pipeline_inputs", {})

    if pipeline_model == "sqft":
        avg_sqft = pipeline_values.get("avg_sqft", pipeline_inputs.get("default_sqft", 10000))
        price_per_sqft = pipeline_values.get("price_per_sqft", pipeline_inputs.get("price_per_sqft", 1))
        return float(opportunities * avg_sqft * price_per_sqft)

    if pipeline_model == "deal_value":
        avg_deal_value = pipeline_values.get(
            "avg_deal_value",
            pipeline_inputs.get("avg_deal_value", 25000),
        )
        return float(opportunities * avg_deal_value)

    return 0.0


def default_assumptions(profile: str) -> dict[str, Any]:
    validate_profile(profile)
    pipeline_inputs = PROFILE_CONFIGS[profile].get("pipeline_inputs", {})
    assumptions: dict[str, Any] = {
        "prep_minutes": 5,
        "call_minutes": 20,
        "admin_minutes": 10,
        "estimated_win_rate": 0.20,
        "estimated_batches_per_week": 1,
    }
    if PROFILE_CONFIGS[profile].get("pipeline_model") == "sqft":
        assumptions["avg_sqft"] = float(pipeline_inputs.get("default_sqft", 10000))
        assumptions["price_per_sqft"] = float(pipeline_inputs.get("price_per_sqft", 1))
    elif PROFILE_CONFIGS[profile].get("pipeline_model") == "deal_value":
        assumptions["avg_deal_value"] = float(pipeline_inputs.get("avg_deal_value", 25000))
    return assumptions


def merge_assumptions(profile: str, incoming: dict[str, Any] | None = None) -> dict[str, Any]:
    assumptions = default_assumptions(profile)
    for key, value in (incoming or {}).items():
        if value is not None and key in assumptions:
            assumptions[key] = value
    return assumptions


def safe_text(value: Any) -> str:
    if value is None or pd.isna(value):
        return ""
    return str(value).strip()


def has_meaningful_text(value: Any) -> bool:
    text = safe_text(value)
    return bool(text and text.casefold() not in {"nan", "none", "null", "undefined", "n/a", "na"})


def any_field_present(row: pd.Series, fields: tuple[str, ...]) -> bool:
    return any(has_meaningful_text(row.get(field)) for field in fields)


def text_blob(row: pd.Series, fields: tuple[str, ...] | None = None) -> str:
    source_fields = fields or tuple(row.index)
    values = [safe_text(row.get(field)) for field in source_fields if has_meaningful_text(row.get(field))]
    return " ".join(values).casefold()


def profile_key_from_config(config: dict[str, Any]) -> str:
    return safe_text(config.get("profile_key")).casefold()


def profile_key_from_row(row: pd.Series) -> str:
    return safe_text(row.get("profile")).casefold() or "construction"


def first_present_value(row: pd.Series, fields: tuple[str, ...]) -> str:
    for field in fields:
        value = safe_text(row.get(field))
        if has_meaningful_text(value):
            return value
    return ""


def project_location_value(row: pd.Series) -> str:
    stored = first_present_value(row, LOCATION_FIELDS)
    if stored:
        return stored
    derived = extract_project_location(row)
    return derived if has_meaningful_text(derived) and derived.casefold() != "not provided" else ""


def project_location_captured(row: pd.Series) -> bool:
    return bool(project_location_value(row))


def project_context_value(row: pd.Series) -> str:
    description = first_present_value(row, PROJECT_CONTEXT_FIELDS)
    if not description:
        return ""
    return "" if description.casefold() in LOW_CONTEXT_PHRASES else description


def project_context_captured(row: pd.Series) -> bool:
    return bool(project_context_value(row))


def project_scope_value(row: pd.Series) -> str:
    explicit = first_present_value(row, ("project_scope", "project_context", "application", "request_details"))
    if explicit:
        return explicit
    description = project_context_value(row)
    return short_text(description, 100) if description else ""


def product_system_need_value(row: pd.Series) -> str:
    explicit = first_present_value(row, ("product", "product_interest", "application"))
    if explicit:
        return explicit
    inquiry = safe_text(row.get("inquiry_type"))
    description = safe_text(row.get("project_description"))
    combined = f"{inquiry} {description}".strip()
    if not combined:
        return ""
    if quote_pricing_intent(row) or technical_review_needed(row):
        return short_text(combined, 90)
    return inquiry if inquiry and inquiry.casefold() not in {"general inquiry"} else ""


def buying_timeline_value(row: pd.Series) -> str:
    explicit = first_present_value(row, TIMELINE_FIELDS)
    if explicit and explicit.casefold() not in {"needs clarification", "not opportunity"}:
        return explicit
    searchable = text_blob(row, ("project_description", "inquiry_type", "next_step", "reasoning"))
    for keyword in TIMELINE_SIGNAL_KEYWORDS:
        if keyword in searchable:
            return keyword.title()
    return ""


def decision_role_value(row: pd.Series) -> str:
    return first_present_value(row, ROLE_FIELDS)


def pricing_or_demo_intent_value(row: pd.Series) -> str:
    inquiry = safe_text(row.get("inquiry_type"))
    searchable = text_blob(row, ("inquiry_type", "project_description", "reasoning"))
    if inquiry and inquiry.casefold() in {"demo request", "pricing request", "quote request", "consultation"}:
        return inquiry
    for keyword in QUOTE_PRICING_KEYWORDS:
        if keyword in searchable:
            return keyword.title()
    if "demo" in searchable:
        return "Demo Request"
    return ""


def key_routing_detail_value(row: pd.Series) -> str:
    explicit = first_present_value(row, USE_CASE_FIELDS[:-1] + CURRENT_STACK_FIELDS + COMPANY_SIZE_FIELDS)
    if explicit:
        return explicit
    description = project_context_value(row)
    if not description:
        return ""
    return short_text(description, 100) if any(keyword in description.casefold() for keyword in SAAS_USE_CASE_KEYWORDS) else short_text(description, 100)


def handoff_field_catalog() -> dict[str, dict[str, Any]]:
    return {
        "project_location": {"label": "Project Location", "value_fn": project_location_value},
        "project_scope": {"label": "Project Scope", "value_fn": project_scope_value},
        "product_system_need": {"label": "Product / System Need", "value_fn": product_system_need_value},
        "timeline": {"label": "Timeline", "value_fn": buying_timeline_value},
        "key_routing_detail": {"label": "Key Routing Detail", "value_fn": key_routing_detail_value},
        "decision_role": {"label": "Decision Role", "value_fn": decision_role_value},
        "buying_timeline": {"label": "Buying Timeline", "value_fn": buying_timeline_value},
        "pricing_or_demo_intent": {"label": "Pricing / Demo Intent", "value_fn": pricing_or_demo_intent_value},
    }


def evaluate_handoff_fields(row: pd.Series, config: dict[str, Any], keys: list[str]) -> list[dict[str, str | bool]]:
    catalog = handoff_field_catalog()
    evaluated: list[dict[str, str | bool]] = []
    for key in keys:
        definition = catalog.get(key)
        if not definition:
            continue
        value = safe_text(definition["value_fn"](row))
        evaluated.append(
            {
                "key": key,
                "label": safe_text(definition["label"]) or key.replace("_", " ").title(),
                "value": value,
                "present": bool(value),
            }
        )
    return evaluated


def quote_pricing_intent(row: pd.Series) -> bool:
    searchable = text_blob(row, ("inquiry_type", "project_description", "reasoning", "next_step", "lead_category"))
    return any(keyword in searchable for keyword in QUOTE_PRICING_KEYWORDS)


def technical_review_needed(row: pd.Series) -> bool:
    route = safe_text(row.get("recommended_route")).casefold()
    if "technical" in route or "support" in route:
        return True
    searchable = text_blob(row, ("inquiry_type", "project_description", "reasoning", "next_step", "location_routing_note"))
    return any(keyword in searchable for keyword in TECHNICAL_REVIEW_KEYWORDS)


def missing_handoff_fields(row: pd.Series, config: dict[str, Any]) -> list[dict[str, str | bool]]:
    return [field for field in evaluate_handoff_fields(row, config, config.get("required_handoff_fields", [])) if not field["present"]]


def missing_priority_fields(row: pd.Series, config: dict[str, Any]) -> list[dict[str, str | bool]]:
    return [field for field in evaluate_handoff_fields(row, config, config.get("missing_info_fields", [])) if not field["present"]]


def handoff_ready(row: pd.Series, config: dict[str, Any], sales_qualified: bool) -> bool:
    if not sales_qualified:
        return False
    return not missing_handoff_fields(row, config)


def project_location_captured_metric(row: pd.Series, config: dict[str, Any]) -> bool:
    if "project_location" not in set(config.get("required_handoff_fields", [])):
        return False
    return project_location_captured(row)


def key_routing_detail_captured(row: pd.Series, config: dict[str, Any]) -> bool:
    key_label = safe_text(config.get("dashboard_labels", {}).get("key_routing_detail", "")).casefold()
    if key_label == "project location":
        return project_location_captured(row)
    return bool(key_routing_detail_value(row))


def missing_critical_context(row: pd.Series, config: dict[str, Any], sales_qualified: bool) -> bool:
    if not sales_qualified:
        return False
    return bool(missing_priority_fields(row, config))


def format_value(value: Any) -> str:
    if value is None or pd.isna(value):
        return "N/A"
    if isinstance(value, float) and value.is_integer():
        return f"{value:.0f}"
    if isinstance(value, (int, float)):
        return f"{value}"
    return str(value)


def short_text(text: str, limit: int = 120) -> str:
    cleaned = " ".join(safe_text(text).split())
    if len(cleaned) <= limit:
        return cleaned
    return cleaned[: limit - 3].rstrip(" ,;:.") + "..."


def lead_display_name(row: pd.Series) -> str:
    first = safe_text(row.get("first_name"))
    last = safe_text(row.get("last_name"))
    full_name = f"{first} {last}".strip()
    if full_name:
        return full_name
    email = safe_text(row.get("email"))
    if email:
        return email
    return "Unknown Lead"


def normalize_phrase_text(text: str) -> str:
    cleaned = " ".join(safe_text(text).replace(";", " ").split())
    return cleaned.strip(" .")


def build_call_why(project_description: str, inquiry_type: str, profile: str = "construction") -> str:
    description = normalize_phrase_text(project_description)
    inquiry = normalize_phrase_text(inquiry_type).lower()
    description_lower = description.lower()

    if description:
        why = description
    elif inquiry:
        why = inquiry_type.strip()
    else:
        return "No lead context provided."

    if inquiry == "quote request" or "quote request" in inquiry:
        if "requested pricing/quote support" not in why.lower():
            why = f"{why}; requested pricing/quote support"
    elif inquiry == "consultation" or "consultation" in inquiry:
        technical_phrase = "needs integration or technical review" if profile == "saas" else "needs spec or technical review"
        if any(term in description_lower for term in ("spec", "spec review", "review", "technical", "integration", "security")):
            if technical_phrase not in why.lower():
                why = f"{why}; {technical_phrase}"
    elif inquiry:
        if inquiry not in description_lower:
            why = f"{why}; inquiry type: {inquiry_type.strip()}"

    if len(why) > 180:
        why = why[:177].rstrip(" ;") + "..."
    return why


def build_call_angle(project_description: str, inquiry_type: str, profile: str = "construction") -> str:
    inquiry = normalize_phrase_text(inquiry_type).lower()
    description = normalize_phrase_text(project_description).lower()
    text = f"{inquiry} {description}"

    if profile == "saas":
        if "quote request" in inquiry or "pricing" in text or "demo" in text:
            return "Open with use case, buying timeline, and demo or pricing goals."
        if "consultation" in inquiry or any(term in text for term in ("integration", "security", "technical", "review")):
            return "Open with implementation needs, current stack, and the next decision step."
        if any(term in text for term in ("urgent", "rollout", "renewal", "procurement", "contract")):
            return "Open with urgency, rollout timing, and stakeholder alignment."
        if any(term in text for term in ("future", "planning", "budget", "later", "evaluating")):
            return "Open with discovery around use case, timeline, and evaluation process."
        return "Open with use case, timeline, and next steps."

    if "quote request" in inquiry or "quote" in text or "pricing" in description:
        return "Open with project scope, timeline, and pricing needs."
    if "consultation" in inquiry or any(term in text for term in ("spec", "review", "technical")):
        return "Open with spec requirements, system details, and next decision step."
    if any(term in text for term in ("urgent", "active job", "active project", "emergency", "needs started", "need started")):
        return "Open with urgency, material needs, and timeline."
    if any(term in text for term in ("future", "planning", "planning stage", "budgeting", "later")):
        return "Open with discovery around scope, timeline, and decision process."
    return "Open with scope, timeline, and next steps."


def project_location_label(row: pd.Series) -> str:
    stored = safe_text(row.get("project_location_display"))
    if stored:
        return stored
    return project_location_value(row)


def display_route(recommended_route: str) -> str:
    return ROUTE_DISPLAY.get(recommended_route, recommended_route or "Unassigned")


def profile_config_for_row(row: pd.Series) -> dict[str, Any]:
    profile = profile_key_from_row(row)
    return PROFILE_CONFIGS.get(profile, PROFILE_CONFIGS["construction"])


def profile_ui_payload(config: dict[str, Any]) -> dict[str, Any]:
    labels = dict(config.get("dashboard_labels", {}))
    copy = dict(config.get("dashboard_copy", {}))
    return {
        "profile": profile_key_from_config(config),
        "industry_name": safe_text(config.get("industry_name")),
        "labels": labels,
        "copy": copy,
        "required_handoff_fields": [
            field["label"] for field in evaluate_handoff_fields(pd.Series(dtype=object), config, config.get("required_handoff_fields", []))
        ],
        "missing_info_fields": [
            field["label"] for field in evaluate_handoff_fields(pd.Series(dtype=object), config, config.get("missing_info_fields", []))
        ],
        "source_quality_assumptions": dict(config.get("source_quality_assumptions", {})),
    }


def key_routing_detail_display(row: pd.Series, config: dict[str, Any]) -> str:
    label = safe_text(config.get("dashboard_labels", {}).get("key_routing_detail", "")).casefold()
    if label == "project location":
        return project_location_label(row)
    return key_routing_detail_value(row)


def missing_field_names(row: pd.Series, config: dict[str, Any]) -> list[str]:
    return [safe_text(field.get("label")) for field in missing_priority_fields(row, config)]


def missing_fields_summary(row: pd.Series, config: dict[str, Any]) -> str:
    missing = [label for label in missing_field_names(row, config) if label]
    return ", ".join(missing) if missing else ""


def compose_handoff_next_action(row: pd.Series, config: dict[str, Any]) -> str:
    existing = safe_text(row.get("next_step"))
    if not bool(row.get("sales_qualified_flag")):
        return existing or "Review and route based on available context."
    missing = [safe_text(field.get("label")) for field in missing_handoff_fields(row, config) if safe_text(field.get("label"))]
    if not missing:
        return existing or "Handoff is ready for sales."
    if profile_key_from_config(config) == "saas":
        return f"Sales attention is warranted, but confirm {', '.join(missing).lower()} before handoff."
    return f"Sales attention is warranted, but confirm {', '.join(missing).lower()} before territory handoff."


def _sentence_fragment(text: str, fallback: str = "") -> str:
    cleaned = normalize_phrase_text(text)
    return cleaned or fallback


def _field_list_text(labels: list[str]) -> str:
    cleaned = [safe_text(label) for label in labels if safe_text(label)]
    if not cleaned:
        return ""
    if len(cleaned) == 1:
        return cleaned[0]
    if len(cleaned) == 2:
        return f"{cleaned[0]} and {cleaned[1]}"
    return f"{', '.join(cleaned[:-1])}, and {cleaned[-1]}"


def handoff_reason_text(row: pd.Series, config: dict[str, Any]) -> str:
    profile = profile_key_from_config(config)
    base = _sentence_fragment(
        build_call_why(
            safe_text(row.get("project_description")),
            safe_text(row.get("inquiry_type")),
            profile,
        ),
        "Qualified inbound opportunity",
    )
    if profile == "saas":
        captured = ["use case"]
        if decision_role_value(row):
            captured.append("decision role")
        if buying_timeline_value(row):
            captured.append("buying timeline")
        if pricing_or_demo_intent_value(row) or quote_pricing_intent(row):
            captured.append("demo or pricing intent")
        return f"{base}. {_field_list_text(captured).capitalize()} captured for sales handoff."

    captured = []
    if project_location_value(row):
        captured.append("project location")
    if project_scope_value(row):
        captured.append("project scope")
    if product_system_need_value(row):
        captured.append("product/system need")
    if buying_timeline_value(row):
        captured.append("timing detail")
    if quote_pricing_intent(row):
        captured.append("quote intent")
    if technical_review_needed(row):
        captured.append("technical review need")
    if not captured:
        captured.append("routing context")
    return f"{base}. {_field_list_text(captured).capitalize()} captured for handoff."


def enrichment_question(row: pd.Series, config: dict[str, Any]) -> str:
    missing_labels = [safe_text(field.get("label")) for field in missing_handoff_fields(row, config) if safe_text(field.get("label"))]
    first_missing = missing_labels[0] if missing_labels else ""
    profile = profile_key_from_config(config)
    if profile == "saas":
        question_map = {
            "Key Routing Detail": "Can you confirm the primary use case, current workflow, or account context for this request?",
            "Decision Role": "Can you confirm who will be involved in the evaluation and final decision?",
            "Buying Timeline": "Can you confirm the buying timeline and who will be involved in the evaluation?",
            "Pricing / Demo Intent": "Can you confirm whether the buyer is asking for a demo, pricing, or both?",
        }
        return question_map.get(first_missing, "Can you confirm the use case, buying timeline, decision role, and demo or pricing intent?")

    question_map = {
        "Project Location": "Can you confirm the project address or city/state so we can route this to the correct sales rep?",
        "Project Scope": "Can you confirm the project scope so sales knows what type of job and surface area is involved?",
        "Product / System Need": "Can you confirm the product or system need so we can route this to the right specialist?",
        "Timeline": "Can you confirm the project timing and when the team needs pricing or product guidance?",
    }
    return question_map.get(first_missing, "Can you confirm the project location, scope, product/system need, and timing so we can route this correctly?")


def review_reason_text(row: pd.Series, config: dict[str, Any]) -> str:
    missing_labels = [safe_text(field.get("label")) for field in missing_priority_fields(row, config) if safe_text(field.get("label"))]
    if missing_labels:
        return f"Needs clarification on {_field_list_text(missing_labels)} before sales routing."
    if profile_key_from_config(config) == "saas":
        return "Needs clarification on use case, buying timeline, current stack, decision role, or demo/pricing urgency."
    return "Needs clarification on project location, scope, product/system need, timeline, or quote urgency."


def review_follow_up_text(config: dict[str, Any]) -> str:
    if profile_key_from_config(config) == "saas":
        return "BDR should clarify use case, buying timeline, current stack, decision role, or demo/pricing urgency."
    return "BDR should clarify project location, scope, product/system need, timeline, or quote urgency."


def operational_next_action(row: pd.Series, config: dict[str, Any]) -> str:
    route = top_level_bucket(row)
    if route == "Routed Away":
        return "Keep out of the main sales queue and document the disposition."
    if bool(row.get("handoff_ready_flag")):
        return "Route to sales for immediate follow-up."
    if bool(row.get("sales_qualified_flag")):
        return "Confirm the missing handoff detail, then route to sales."
    return review_follow_up_text(config)


def routed_away_reason_text(row: pd.Series) -> str:
    category = routed_away_subreason(row)
    if category == "Support Redirect":
        return "Route this lead to support or customer service instead of the main sales queue."
    if category == "No Action":
        return "No sales action is recommended based on the current inquiry."
    if category == "Disqualified":
        return "Lead does not meet qualification requirements for the main sales queue."
    if category == "Out of Geography":
        return "Lead falls outside the supported sales geography."
    if category == "Low Fit":
        return "Lead does not show enough fit or intent for the main sales queue."
    return "Keep this lead out of the main sales queue and document the disposition."


def _normalized_label(value: Any) -> str:
    return safe_text(value).casefold()


def normalize_top_level_label(value: Any) -> str | None:
    label = TOP_LEVEL_LABEL_MAP.get(_normalized_label(value))
    if label in TOP_LEVEL_BUCKETS:
        return label
    return None


def top_level_bucket(row: pd.Series) -> str:
    category = safe_text(row.get("lead_category"))
    category_bucket = normalize_top_level_label(category)
    if category_bucket:
        return category_bucket

    route_bucket = normalize_top_level_label(row.get("recommended_route"))
    if route_bucket:
        return route_bucket

    for field in ("top_level_bucket", "operator_path", "route_label", "routing_bucket"):
        label_bucket = normalize_top_level_label(row.get(field))
        if label_bucket:
            return label_bucket

    timing = safe_text(row.get("opportunity_timing")).casefold()
    if timing == "immediate":
        return "Call Now"
    if timing in {"future", "needs clarification"}:
        return "Needs Follow-Up"
    if timing in {"support redirect", "not opportunity"}:
        return "Routed Away"
    return "Routed Away"


def routed_away_subreason(row: pd.Series) -> str:
    country = safe_text(row.get("country")).casefold()
    supported = set(PROFILE_CONFIGS.get(profile_key_from_row(row), PROFILE_CONFIGS["construction"]).get("supported_countries", []))
    if country and country not in supported:
        return "Out of Geography"
    route = safe_text(row.get("recommended_route"))
    if route == "Support / Technical / Customer Service":
        return "Support Redirect"
    if route == "No Sales Action":
        return "No Action"
    if route == "Disqualify":
        return "Disqualified"
    category = safe_text(row.get("lead_category"))
    if category in {"Low / Unqualified", "Fail / Spam or Out of Region"}:
        return "Low Fit"
    return "Other"


def operator_path(row: pd.Series) -> str:
    return top_level_bucket(row)


def scored_dataframe_from_records(records: list[dict[str, Any]]) -> pd.DataFrame:
    return pd.DataFrame.from_records(records)


def call_plan_sections(df: pd.DataFrame) -> dict[str, Any]:
    working_df = df.copy()
    profile = safe_text(working_df.iloc[0].get("profile")).casefold() if not working_df.empty else "construction"
    config = PROFILE_CONFIGS.get(profile, PROFILE_CONFIGS["construction"])
    ui = profile_ui_payload(config)
    key_detail_label = ui["labels"].get("key_routing_detail", "Key Routing Detail")
    sales_qualified_label = ui["labels"].get("sales_qualified", "Sales-qualified leads")
    handoff_ready_label = ui["labels"].get("handoff_ready", "Handoff-ready leads")
    needs_enrichment_label = ui["labels"].get("needs_enrichment", "Needs enrichment before handoff")
    working_df["top_level_bucket"] = working_df.apply(top_level_bucket, axis=1)
    top_call_limit = 10
    immediate_df = working_df[working_df["top_level_bucket"] == "Call Now"].sort_values(
        by="lead_score", ascending=False
    )
    follow_up_df = working_df[working_df["top_level_bucket"] == "Needs Follow-Up"].sort_values(
        by="lead_score", ascending=False
    )
    routed_away_df = working_df[working_df["top_level_bucket"] == "Routed Away"].copy()
    routed_away_df["subreason"] = routed_away_df.apply(routed_away_subreason, axis=1)
    sales_count = int(len(immediate_df))
    follow_up_count = int(len(follow_up_df))
    routed_away_count = int(len(routed_away_df))
    routed_reasons = routed_away_df["subreason"].value_counts()
    support_count = int(routed_reasons.get("Support Redirect", 0))
    no_action_count = int(routed_reasons.get("No Action", 0))
    low_fit_count = int(routed_reasons.get("Low Fit", 0))
    disqualify_count = int(routed_reasons.get("Disqualified", 0))
    out_of_geography_count = int(routed_reasons.get("Out of Geography", 0))
    other_count = int(routed_reasons.get("Other", 0))
    counts = {
        "total_leads": int(len(working_df)),
        "call_now": sales_count,
        "future_follow_up": follow_up_count,
        "routed_away": routed_away_count,
        "top_calls": int(min(len(immediate_df), top_call_limit)),
        "handoff_ready": int(pd.to_numeric(working_df.get("handoff_ready_flag"), errors="coerce").fillna(0).sum()) if "handoff_ready_flag" in working_df else 0,
        "needs_enrichment": int(pd.to_numeric(working_df.get("needs_enrichment_before_handoff_flag"), errors="coerce").fillna(0).sum()) if "needs_enrichment_before_handoff_flag" in working_df else 0,
    }

    def build_items(source_df: pd.DataFrame, limit: int) -> list[dict[str, str]]:
        items = []
        for _, lead in source_df.head(limit).iterrows():
            detail_value = key_routing_detail_display(lead, config)
            items.append(
                {
                    "name": lead_display_name(lead),
                    "company": safe_text(lead.get("company_name")) or "Unknown Company",
                    "score": f"{float(lead.get('lead_score')):.0f}" if pd.notna(lead.get("lead_score")) else "N/A",
                    "why": build_call_why(
                        safe_text(lead.get("project_description")),
                        safe_text(lead.get("inquiry_type")),
                        profile,
                    ),
                    "key_routing_detail": detail_value,
                }
            )
        return items

    def handoff_rows(source_df: pd.DataFrame) -> list[dict[str, str]]:
        rows = []
        for _, lead in source_df.sort_values(by="lead_score", ascending=False).iterrows():
            route_label = top_level_bucket(lead)
            sales_qualified_flag = bool(lead.get("sales_qualified_flag")) or route_label == "Call Now"
            handoff_ready_flag = bool(lead.get("handoff_ready_flag"))
            needs_enrichment_flag = bool(lead.get("needs_enrichment_before_handoff_flag"))
            routed_category = routed_away_subreason(lead) if route_label == "Routed Away" else ""
            routed_reason = routed_away_reason_text(lead) if route_label == "Routed Away" else ""
            rows.append(
                {
                    "lead": lead_display_name(lead),
                    "company": safe_text(lead.get("company_name")) or "Unknown Company",
                    "score": f"{float(lead.get('lead_score')):.0f}" if pd.notna(lead.get("lead_score")) else "N/A",
                    "routing_bucket": route_label or "Unassigned",
                    "key_routing_detail": key_routing_detail_display(lead, config),
                    "next_action": operational_next_action(lead, config),
                    "missing_context": safe_text(lead.get("missing_handoff_fields_display")) or missing_fields_summary(lead, config),
                    "why_context": routed_reason or (handoff_reason_text(lead, config) if handoff_ready_flag else review_reason_text(lead, config)),
                    "handoff_reason": handoff_reason_text(lead, config),
                    "review_reason": routed_reason or review_reason_text(lead, config),
                    "suggested_follow_up": review_follow_up_text(config),
                    "suggested_follow_up_question": enrichment_question(lead, config),
                    "missing_detail": safe_text(lead.get("missing_handoff_fields_display")) or missing_fields_summary(lead, config),
                    "sales_qualified": sales_qualified_flag,
                    "handoff_ready": handoff_ready_flag,
                    "needs_enrichment_before_handoff": needs_enrichment_flag,
                    "routed_away_category": routed_category,
                }
            )
        return rows

    return {
        "meta": counts,
        "profile_ui": ui,
        "executive_summary": [
            (
                f"Reviewed {counts['total_leads']:,} leads. {sales_qualified_label}: {counts['call_now']:,}. "
                f"{handoff_ready_label}: {counts['handoff_ready']:,}. {needs_enrichment_label}: {counts['needs_enrichment']:,}."
            ),
            (
                f"Call Now queue: {counts['call_now']:,}. Needs Follow-Up queue: {counts['future_follow_up']:,}. "
                f"Top immediate queue sample size: {counts['top_calls']:,}."
            ),
        ],
        "top_calls": build_items(immediate_df, top_call_limit),
        "future_follow_up": build_items(follow_up_df, 6),
        "bdr_handoff": handoff_rows(working_df),
        "routing_notes": [
            ui["copy"].get("missing_info") or f"Needs Follow-Up queue: {follow_up_count:,} leads requiring additional qualification detail.",
            f"{sales_qualified_label}: {sales_count:,} | {handoff_ready_label}: {counts['handoff_ready']:,} | {needs_enrichment_label}: {counts['needs_enrichment']:,}",
            (
                f"Support Redirect: {support_count:,} | No Action: {no_action_count:,} | "
                f"Low Fit: {low_fit_count:,} | Disqualified: {disqualify_count:,} | Out of Geography: {out_of_geography_count:,} | Other: {other_count:,}"
            ),
            (
                f"Use {key_detail_label.lower()} and the profile-specific handoff fields to keep routing consistent."
            ),
        ],
    }


def generate_call_report(df: pd.DataFrame) -> str:
    if df is None or df.empty:
        return "BDR Handoff\n\nNo scored leads available."

    required = {"lead_score", "recommended_route", "opportunity_timing"}
    missing = required - set(df.columns)
    if missing:
        missing_cols = ", ".join(sorted(missing))
        return (
            "BDR Handoff\n\n"
            f"Cannot generate report: missing required columns ({missing_cols})."
        )

    sections = call_plan_sections(df)
    profile_ui = sections.get("profile_ui", {})
    key_detail_label = profile_ui.get("labels", {}).get("key_routing_detail", "Key Routing Detail")
    lines = [
        "BDR Handoff",
        "=" * 11,
        "",
        "1. Executive Summary",
        *sections["executive_summary"],
        "",
        "2. Top Calls",
    ]

    if not sections["top_calls"]:
        lines.append("No immediate opportunities found in this batch.")
    else:
        for idx, item in enumerate(sections["top_calls"], start=1):
            detail_line = [f"   {key_detail_label}: {item['key_routing_detail']}"] if item.get("key_routing_detail") else []
            lines.extend(
                [
                    f"{idx}. {item['name']} - {item['company']}",
                    f"   Score: {item['score']}",
                    *detail_line,
                    f"   Why: {item['why']}",
                ]
            )

    lines.extend(["", "3. Needs Follow-Up"])
    if not sections["future_follow_up"]:
        lines.append("No needs follow-up opportunities found in this batch.")
    else:
        for idx, item in enumerate(sections["future_follow_up"], start=1):
            detail_line = [f"   {key_detail_label}: {item['key_routing_detail']}"] if item.get("key_routing_detail") else []
            lines.extend(
                [
                    f"{idx}. {item['name']} - {item['company']}",
                    f"   Score: {item['score']}",
                    *detail_line,
                    f"   Why: {item['why']}",
                ]
            )

    lines.extend(["", "4. Routing Notes", *sections["routing_notes"]])
    return "\n".join(lines)


def _clean_records(df: pd.DataFrame) -> list[dict[str, Any]]:
    clean_df = df.astype(object).where(pd.notna(df), None)
    return clean_df.to_dict(orient="records")


def _lead_payload(row: pd.Series, rank: int | None = None) -> dict[str, Any]:
    config = profile_config_for_row(row)
    profile = profile_key_from_config(config)
    location_note = safe_text(row.get("location_routing_note"))
    why_text = build_call_why(safe_text(row.get("project_description")), safe_text(row.get("inquiry_type")), profile)
    why_preview = f"{why_text} {location_note}".strip() if location_note else why_text
    payload = {key: (None if pd.isna(value) else value) for key, value in row.to_dict().items()}
    payload.update(
        {
            "id": int(row.name) if isinstance(row.name, int) else str(row.name),
            "rank": rank,
            "name": lead_display_name(row),
            "company": safe_text(row.get("company_name")) or "Unknown Company",
            "title": safe_text(row.get("job_title")) or "Role not provided",
            "score": float(row.get("lead_score")) if pd.notna(row.get("lead_score")) else None,
            "score_label": format_value(row.get("lead_score")),
            "route_label": top_level_bucket(row),
            "operator_path": operator_path(row),
            "profile": profile,
            "why": why_text,
            "why_short": short_text(why_preview, 118),
            "call_angle": build_call_angle(safe_text(row.get("project_description")), safe_text(row.get("inquiry_type")), profile),
            "project_location_display": project_location_label(row),
            "key_routing_detail_display": key_routing_detail_display(row, config),
            "missing_handoff_fields_display": missing_fields_summary(row, config),
            "handoff_next_step": compose_handoff_next_action(row, config),
            "location_routing_note": location_note,
        }
    )
    return payload


def _ranked_payload(df: pd.DataFrame) -> list[dict[str, Any]]:
    ranked = df.sort_values(by="lead_score", ascending=False).reset_index(drop=False)
    payloads = []
    for rank, (_, row) in enumerate(ranked.iterrows(), start=1):
        original_index = row.get("index")
        row = row.drop(labels=["index"])
        row.name = int(original_index) if pd.notna(original_index) else rank - 1
        payloads.append(_lead_payload(row, rank))
    return payloads


def _routing_distribution(scored_df: pd.DataFrame) -> list[dict[str, Any]]:
    paths = scored_df["top_level_bucket"].value_counts().reindex(TOP_LEVEL_BUCKETS, fill_value=0)
    return [{"label": label, "count": int(count)} for label, count in paths.items()]


def _legacy_routing_label(row: pd.Series) -> str:
    category = safe_text(row.get("lead_category"))
    route = safe_text(row.get("recommended_route"))
    timing = safe_text(row.get("opportunity_timing"))

    if category == "High / Sales Ready" or route == "Sales" or timing == "Immediate":
        return "Sales Ready"
    if timing == "Future":
        return "Future Follow-Up"
    if category == "Medium / BDR Pre-Qualify" or route == "BDR":
        return "BDR Follow-Up"
    if category == "Support Redirect" or route == "Support / Technical / Customer Service":
        return "Support Redirect"
    return "Low / Fail"


def _legacy_routing_distribution(scored_df: pd.DataFrame) -> list[dict[str, Any]]:
    labels = (
        scored_df.assign(legacy_routing_label=scored_df.apply(_legacy_routing_label, axis=1))["legacy_routing_label"]
        .value_counts()
        .reindex(
            ["Sales Ready", "Future Follow-Up", "BDR Follow-Up", "Support Redirect", "Low / Fail"],
            fill_value=0,
        )
    )
    return [{"label": label, "count": int(count)} for label, count in labels.items()]


def build_score_response(
    scored_df: pd.DataFrame,
    profile: str,
    assumptions: dict[str, Any] | None = None,
    source_label: str = "Demo data",
    using_demo_data: bool = True,
) -> dict[str, Any]:
    assumptions = merge_assumptions(profile, assumptions)
    config = PROFILE_CONFIGS[profile]
    profile_ui = profile_ui_payload(config)

    total_leads = len(scored_df)
    scored_df = scored_df.copy()
    scored_df["profile"] = profile
    scored_df["top_level_bucket"] = scored_df.apply(top_level_bucket, axis=1)
    scored_df["is_actionable"] = scored_df["top_level_bucket"].isin({"Call Now", "Needs Follow-Up"})
    scored_df["sales_qualified_flag"] = scored_df["top_level_bucket"] == "Call Now"
    scored_df["project_location_captured_flag"] = scored_df.apply(project_location_captured, axis=1)
    scored_df["project_context_captured_flag"] = scored_df.apply(project_context_captured, axis=1)
    scored_df["quote_pricing_intent_flag"] = scored_df.apply(quote_pricing_intent, axis=1)
    scored_df["technical_review_needed_flag"] = scored_df.apply(technical_review_needed, axis=1)
    scored_df["key_routing_detail_captured_flag"] = scored_df.apply(lambda row: key_routing_detail_captured(row, config), axis=1)
    scored_df["required_handoff_fields_display"] = scored_df.apply(
        lambda row: ", ".join(field["label"] for field in evaluate_handoff_fields(row, config, config.get("required_handoff_fields", []))),
        axis=1,
    )
    scored_df["missing_handoff_fields_display"] = scored_df.apply(lambda row: missing_fields_summary(row, config), axis=1)
    scored_df["handoff_ready_flag"] = scored_df.apply(
        lambda row: handoff_ready(row, config, bool(row.get("sales_qualified_flag"))),
        axis=1,
    )
    scored_df["needs_enrichment_before_handoff_flag"] = scored_df["sales_qualified_flag"] & ~scored_df["handoff_ready_flag"]
    scored_df["handoff_next_step"] = scored_df.apply(lambda row: compose_handoff_next_action(row, config), axis=1)
    scored_df["missing_critical_context_flag"] = scored_df.apply(
        lambda row: missing_critical_context(row, config, bool(row.get("sales_qualified_flag"))),
        axis=1,
    )
    immediate_df = scored_df[scored_df["top_level_bucket"] == "Call Now"]
    follow_up_df = scored_df[scored_df["top_level_bucket"] == "Needs Follow-Up"]
    bdr_df = scored_df[scored_df["top_level_bucket"] == "Needs Follow-Up"]
    routed_away_df = scored_df[scored_df["top_level_bucket"] == "Routed Away"]
    low_fit_df = scored_df[scored_df["lead_category"].isin(["Low / Unqualified", "Fail / Spam or Out of Region"])]

    high_count = int((scored_df["lead_category"] == "High / Sales Ready").sum())
    support_count = int(
        scored_df.apply(
            lambda row: safe_text(row.get("recommended_route")) == "Support / Technical / Customer Service"
            or safe_text(row.get("lead_category")) == "Support Redirect",
            axis=1,
        ).sum()
    )
    low_count = int((scored_df["lead_category"] == "Low / Unqualified").sum())
    fail_count = int((scored_df["lead_category"] == "Fail / Spam or Out of Region").sum())
    routed_away_count = int(len(routed_away_df))
    opportunities_created = len(immediate_df) + len(follow_up_df)

    missing_context_count = int(
        scored_df.apply(
            lambda row: (
                not bool(row.get("project_intent_flag"))
                or pd.isna(row.get("project_description"))
                or str(row.get("project_description")).strip() == ""
                or str(row.get("project_description")).strip().lower() in LOW_CONTEXT_PHRASES
            ),
            axis=1,
        ).sum()
    )
    sales_qualified_count = int(scored_df["sales_qualified_flag"].sum())
    handoff_ready_count = int(scored_df["handoff_ready_flag"].sum())
    needs_enrichment_before_handoff_count = int(scored_df["needs_enrichment_before_handoff_flag"].sum())
    missing_critical_context_count = int(scored_df["missing_critical_context_flag"].sum())
    project_location_captured_count = int(scored_df["project_location_captured_flag"].sum())
    key_routing_detail_captured_count = int(scored_df["key_routing_detail_captured_flag"].sum())
    project_context_captured_count = int(scored_df["project_context_captured_flag"].sum())
    quote_pricing_intent_count = int(scored_df["quote_pricing_intent_flag"].sum())
    technical_review_needed_count = int(scored_df["technical_review_needed_flag"].sum())

    minutes_recovered_per_avoided_lead = (
        int(assumptions["prep_minutes"]) + int(assumptions["call_minutes"]) + int(assumptions["admin_minutes"])
    )
    estimated_bdr_minutes_recovered = int(routed_away_count * minutes_recovered_per_avoided_lead)
    estimated_bdr_hours_recovered = (
        estimated_bdr_minutes_recovered / 60 if estimated_bdr_minutes_recovered else 0
    )
    projected_weekly_bdr_minutes_recovered = int(
        estimated_bdr_minutes_recovered * int(assumptions["estimated_batches_per_week"])
    )
    projected_weekly_bdr_hours_recovered = (
        projected_weekly_bdr_minutes_recovered / 60 if projected_weekly_bdr_minutes_recovered else 0
    )

    pipeline_kwargs = {}
    if "avg_sqft" in assumptions:
        pipeline_kwargs["avg_sqft"] = float(assumptions["avg_sqft"])
    if "price_per_sqft" in assumptions:
        pipeline_kwargs["price_per_sqft"] = float(assumptions["price_per_sqft"])
    if "avg_deal_value" in assumptions:
        pipeline_kwargs["avg_deal_value"] = float(assumptions["avg_deal_value"])

    estimated_pipeline_value = calculate_pipeline(profile, opportunities_created, **pipeline_kwargs)
    estimated_revenue_value = float(estimated_pipeline_value * float(assumptions["estimated_win_rate"]))
    pipeline_per_actionable_lead = (estimated_pipeline_value / opportunities_created) if opportunities_created else 0.0
    scored_df["allocated_pipeline_value"] = scored_df["is_actionable"].apply(
        lambda is_actionable: pipeline_per_actionable_lead if is_actionable else 0.0
    )

    scored_csv = scored_df.to_csv(index=False)

    return {
        "profile": profile,
        "profile_ui": profile_ui,
        "source": {
            "label": source_label,
            "using_demo_data": using_demo_data,
            "status": "Demo data active" if using_demo_data else "Uploaded file active",
        },
        "summary": {
            "total_leads": total_leads,
            "high_sales_ready": high_count,
            "sales_qualified": sales_qualified_count,
            "call_now": int(len(immediate_df)),
            "future_follow_up": int(len(follow_up_df)),
            "bdr_follow_up": int(len(bdr_df)),
            "support_redirect": support_count,
            "low_unqualified": low_count,
            "fail_or_spam": fail_count,
            "routed_away": routed_away_count,
            "estimated_pipeline": estimated_pipeline_value,
            "estimated_revenue": estimated_revenue_value,
            "time_recovered_hours": estimated_bdr_hours_recovered,
            "time_recovered_minutes": estimated_bdr_minutes_recovered,
            "weekly_time_recovered_hours": projected_weekly_bdr_hours_recovered,
            "weekly_time_recovered_minutes": projected_weekly_bdr_minutes_recovered,
            "missing_context_count": missing_context_count,
            "missing_context_percent": (missing_context_count / total_leads) if total_leads else 0.0,
            "handoff_ready": handoff_ready_count,
            "territory_ready": handoff_ready_count,
            "needs_enrichment_before_handoff": needs_enrichment_before_handoff_count,
            "missing_critical_context": missing_critical_context_count,
            "project_location_captured": project_location_captured_count,
            "key_routing_detail_captured": key_routing_detail_captured_count,
            "project_context_captured": project_context_captured_count,
            "quote_pricing_intent": quote_pricing_intent_count,
            "technical_review_needed": technical_review_needed_count,
            "estimated_time_saved": estimated_bdr_hours_recovered,
        },
        "assumptions": assumptions,
        "routing_distribution": _routing_distribution(scored_df),
        "routing_distribution_legacy": _legacy_routing_distribution(scored_df),
        "call_now": _ranked_payload(immediate_df),
        "future_follow_up": _ranked_payload(follow_up_df),
        "bdr_follow_up": _ranked_payload(bdr_df),
        "routed_away": _ranked_payload(routed_away_df),
        "low_fit": _ranked_payload(low_fit_df),
        "full_worklist": _ranked_payload(scored_df),
        "export": {
            "filename": f"scored_leads_{profile}.csv",
            "csv": scored_csv,
            "csv_base64": base64.b64encode(scored_csv.encode("utf-8")).decode("ascii"),
        },
    }


def score_demo(profile: str, assumptions: dict[str, Any] | None = None) -> dict[str, Any]:
    source_df = load_demo_data(profile)
    scored_df = score_leads(source_df, profile)
    return build_score_response(
        scored_df,
        profile,
        assumptions,
        source_label=f"No file uploaded. Loaded demo data: {DEMO_FILES[profile].name}",
        using_demo_data=True,
    )
