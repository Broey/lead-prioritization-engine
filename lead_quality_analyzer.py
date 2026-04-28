import argparse
import re
from pathlib import Path

import pandas as pd

from configs import PROFILE_CONFIGS


DEFAULT_INPUT_FILE = Path("demo_leads.csv")
DEFAULT_OUTPUT_FILE = Path("scored_leads.csv")
DEFAULT_PROFILE = "construction"

PERSONAL_EMAIL_DOMAINS = {"gmail.com", "yahoo.com", "hotmail.com", "outlook.com"}

SUPPORT_INQUIRY_TYPES = {
    "product support",
    "technical support",
    "customer service",
}

PARTNERSHIP_INQUIRY_TYPES = {
    "partnership inquiry",
    "partnership",
}

NO_CONTEXT_PHRASES = {
    "no context",
    "no details",
    "no details provided",
    "just looking for information",
    "looking at options",
    "looking at options for a",
    "collaboration request",
    "test submission",
    "learning about products",
    "house repair question",
    "just browsing",
}

BUSINESS_ENTITY_MARKERS = [
    "llc",
    "inc",
    "corp",
    "co",
    "company",
    "ltd",
    "group",
    "systems",
    "software",
    "solutions",
    "technologies",
    "labs",
    "analytics",
    "platform",
    "construction",
    "engineering",
    "properties",
]

IMMEDIATE_SIGNAL_KEYWORDS = {
    "quote",
    "pricing",
    "urgent",
    "active",
    "asap",
    "bid",
    "materials needed",
    "sourcing",
    "current project",
    "immediate assistance",
}

FUTURE_BLOCKING_IMMEDIATE_KEYWORDS = {
    "urgent",
    "asap",
    "active",
    "immediate",
    "bid due",
    "materials needed",
    "need pricing quickly",
}

FUTURE_SIGNAL_KEYWORDS = {
    "future",
    "upcoming",
    "planning",
    "evaluating",
    "exploring",
    "considering",
    "early-stage",
    "reviewing options",
    "potential project",
}


def norm_text(value) -> str:
    if value is None:
        return ""
    if pd.isna(value):
        return ""
    return str(value).strip().lower()


def has_meaningful_text(value, min_len: int = 4) -> bool:
    text = norm_text(value)
    return len(text) >= min_len and text not in {"na", "n/a", "none", "unknown", "-"}


def has_any_keyword(text: str, keywords) -> bool:
    normalized = norm_text(text)
    return any(keyword in normalized for keyword in keywords)


def count_keyword_matches(text: str, keywords) -> int:
    normalized = norm_text(text)
    return sum(1 for keyword in keywords if keyword in normalized)


def is_business_email(email: str) -> bool:
    email = norm_text(email)
    if "@" not in email:
        return False
    domain = email.split("@")[-1]
    return domain not in PERSONAL_EMAIL_DOMAINS


def is_personal_email(email: str) -> bool:
    email = norm_text(email)
    if "@" not in email:
        return False
    domain = email.split("@")[-1]
    return domain in PERSONAL_EMAIL_DOMAINS


def has_phone(phone_number: str) -> bool:
    digits = re.sub(r"\D", "", norm_text(phone_number))
    return len(digits) >= 7


def has_extension(phone_number: str) -> bool:
    return bool(re.search(r"\b(?:ext\.?|extension|x)\s*\d+\b", norm_text(phone_number), flags=re.IGNORECASE))


def company_is_weak(company_name: str) -> bool:
    company = norm_text(company_name)
    if not company:
        return True
    weak_values = {"na", "n/a", "none", "unknown", "self", "individual", "personal"}
    return company in weak_values


def is_commercial_company(company_name: str) -> bool:
    company = norm_text(company_name)
    if not company:
        return False
    return any(marker in company for marker in BUSINESS_ENTITY_MARKERS)


def is_support_inquiry(inquiry_type: str, config) -> bool:
    inquiry = norm_text(inquiry_type)
    if inquiry in SUPPORT_INQUIRY_TYPES:
        return True
    return has_any_keyword(inquiry, config["support_keywords"]) or "support" in inquiry


def is_partnership_inquiry(inquiry_type: str) -> bool:
    inquiry = norm_text(inquiry_type)
    return inquiry in PARTNERSHIP_INQUIRY_TYPES or "partnership" in inquiry


def score_icp_fit(job_title: str, company_name: str, config):
    title = norm_text(job_title)
    company = norm_text(company_name)
    industry_name = norm_text(config["industry_name"])

    if has_any_keyword(title, config["non_target_roles"]):
        return -3, "non-target role"

    if has_any_keyword(title, config["target_roles"]):
        return 3, "target role fit"

    if has_any_keyword(title, config["adjacent_roles"]):
        return 1, "adjacent role fit"

    if not company_is_weak(company) and (industry_name in company or is_commercial_company(company)):
        return 1, "company appears commercially relevant"

    return 1, "adjacent or unclear role"


def score_context_level(project_intent_flag, project_description: str, config):
    description = norm_text(project_description)
    intent_flag = norm_text(project_intent_flag)

    if not description:
        return 0, "no useful context"
    if any(phrase in description for phrase in NO_CONTEXT_PHRASES):
        return 0, "no useful context"

    clear_keyword_pool = config["high_intent_keywords"] + config["medium_intent_keywords"]
    clear_matches = count_keyword_matches(description, clear_keyword_pool)

    if intent_flag == "true":
        clear_matches += 1

    if clear_matches >= 3 or len(description) >= 80:
        return 3, "clear project details"

    if clear_matches >= 1:
        return 1, "some context provided"

    return 0, "no useful context"


def score_intent_strength(inquiry_type: str, project_description: str, project_intent_flag, config):
    inquiry = norm_text(inquiry_type)
    description = norm_text(project_description)
    intent_flag_text = norm_text(project_intent_flag)
    combined = f"{inquiry} {description}".strip()

    if has_any_keyword(combined, config["disqualifier_keywords"]):
        return -2, "disqualifier keyword present"

    if is_support_inquiry(inquiry, config):
        if has_any_keyword(combined, config["high_intent_keywords"]):
            return 3, "strong business intent within support context"
        return 0, "support inquiry without strong business intent"

    if inquiry in {"quote request", "rfq", "demo request", "pricing request"}:
        if has_any_keyword(combined, config["high_intent_keywords"]):
            return 4, "strong purchase/project intent"
        if has_any_keyword(combined, config["medium_intent_keywords"]):
            return 2, "evaluation-stage intent"
        return 1, "quote/demo/pricing inquiry"

    if inquiry == "consultation":
        if has_any_keyword(combined, config["high_intent_keywords"]):
            return 3, "consultation with strong buying intent"
        if has_any_keyword(combined, config["medium_intent_keywords"]) or intent_flag_text in {"future", "planning", "true"}:
            return 2, "future or early-planning intent"
        return 1, "consultation intent"

    if inquiry == "general inquiry":
        if has_any_keyword(combined, config["high_intent_keywords"]):
            return 2, "general inquiry with buying signals"
        if has_any_keyword(combined, config["medium_intent_keywords"]):
            return 1, "general inquiry with useful business context"
        if has_any_keyword(combined, config["low_intent_keywords"]):
            return 0, "low-intent exploratory inquiry"
        return 0, "no clear intent"

    if has_any_keyword(combined, config["high_intent_keywords"]):
        return 3, "strong intent from project language"
    if has_any_keyword(combined, config["medium_intent_keywords"]):
        return 1, "moderate intent from project language"
    return 0, "no clear intent"


def score_data_quality(email: str, company_name: str, phone_number: str):
    personal_email = is_personal_email(email)
    business_email = is_business_email(email)
    has_company = has_meaningful_text(company_name) and not company_is_weak(company_name)
    has_valid_phone = has_phone(phone_number)

    score = 0
    reason_bits = []

    if personal_email:
        score -= 2
        reason_bits.append("personal email")

    if business_email and has_company and has_valid_phone:
        score += 2
        reason_bits.append("business email + company + phone")
    elif business_email and has_company:
        score += 1
        reason_bits.append("business email + company")
    elif personal_email:
        reason_bits.append("personal email")
    else:
        reason_bits.append("limited contact/company quality")

    if has_valid_phone and has_extension(phone_number):
        score += 1
        reason_bits.append("phone extension detected")

    return score, ", ".join(reason_bits)


def has_missing_usable_identity(email: str, company_name: str, phone_number: str) -> bool:
    has_email = has_meaningful_text(email, min_len=1)
    has_company = has_meaningful_text(company_name) and not company_is_weak(company_name)
    has_phone_number = has_phone(phone_number)
    return not has_email and not has_company and not has_phone_number


def is_construction_profile(config) -> bool:
    return norm_text(config.get("industry_name")) == "construction"


def extract_project_location(row: pd.Series) -> str:
    for field in ("project_address", "project_location", "address"):
        value = row.get(field)
        if has_meaningful_text(value, min_len=2):
            return str(value).strip()

    city = str(row.get("city") or "").strip()
    state = str(row.get("state") or row.get("province") or row.get("region") or "").strip()
    postal = str(row.get("zip") or row.get("zip_code") or row.get("postal_code") or "").strip()

    locality_parts = [part for part in [city, state] if has_meaningful_text(part, min_len=2)]
    locality = ", ".join(locality_parts)
    if has_meaningful_text(postal, min_len=2):
        return f"{locality} {postal}".strip() if locality else postal
    return locality


def has_active_project_intent(inquiry_type: str, project_description: str, project_intent_flag, intent_score: int, context_score: int, config) -> bool:
    inquiry = norm_text(inquiry_type)
    combined = f"{inquiry} {norm_text(project_description)}".strip()
    intent_flag_text = norm_text(project_intent_flag)
    return (
        (intent_flag_text == "true" and inquiry in {"quote request", "rfq", "pricing request"})
        or (intent_score >= 3 and context_score >= 1)
        or has_any_keyword(combined, IMMEDIATE_SIGNAL_KEYWORDS)
    )


def evaluate_project_location_context(row: pd.Series, config, context_score: int, intent_score: int) -> tuple[str, str, bool]:
    location = extract_project_location(row)
    if not is_construction_profile(config):
        return location, "Location not used for this profile", False

    active_project = has_active_project_intent(
        row.get("inquiry_type"),
        row.get("project_description"),
        row.get("project_intent_flag"),
        intent_score,
        context_score,
        config,
    )
    if not active_project:
        return location, "Project location not required for current routing", False
    if location:
        return location, "Project location present for territory routing", False
    return "", "Project location needed before routing", True


def has_strong_project_or_revenue_intent(inquiry_type: str, project_description: str, context_score: int, intent_score: int, config) -> bool:
    if intent_score >= 3:
        return True
    combined = f"{norm_text(inquiry_type)} {norm_text(project_description)}"
    return has_any_keyword(combined, config["high_intent_keywords"])


def has_sales_engagement_need(inquiry_type: str, intent_score: int, context_score: int) -> bool:
    inquiry = norm_text(inquiry_type)
    return inquiry in {"quote request", "consultation", "demo request", "pricing request"} and (
        intent_score >= 2 or context_score >= 1
    )


def contains_spam_signals(row: pd.Series, config) -> bool:
    combined = " ".join(
        [
            norm_text(row.get("first_name")),
            norm_text(row.get("last_name")),
            norm_text(row.get("email")),
            norm_text(row.get("company_name")),
            norm_text(row.get("project_description")),
            norm_text(row.get("inquiry_type")),
        ]
    )
    for keyword in config["disqualifier_keywords"]:
        if re.search(rf"\b{re.escape(keyword)}\b", combined):
            return True
    return False


def classify_lead(
    total_score: int,
    country: str,
    inquiry_type: str,
    project_description: str,
    icp_score: int,
    context_score: int,
    intent_score: int,
    data_score: int,
    homeowner_fail: bool,
    spam_or_invalid: bool,
    location_clarification_required: bool,
    config,
):
    normalized_country = norm_text(country)
    normalized_inquiry = norm_text(inquiry_type)

    if homeowner_fail:
        return "Fail / Spam or Out of Region", "Disqualify", "Disqualify homeowner lead without commercial entity tie"

    if normalized_country not in set(config["supported_countries"]):
        return "Fail / Spam or Out of Region", "Disqualify", "Out of supported geography"

    if spam_or_invalid:
        return "Fail / Spam or Out of Region", "Disqualify", "Spam/test/invalid submission"

    if is_support_inquiry(normalized_inquiry, config) and not has_strong_project_or_revenue_intent(
        normalized_inquiry, project_description, context_score, intent_score, config
    ):
        return (
            "Support Redirect",
            "Support / Technical / Customer Service",
            "Support inquiry without strong revenue/project intent",
        )

    if is_partnership_inquiry(normalized_inquiry) and not has_strong_project_or_revenue_intent(
        normalized_inquiry, project_description, context_score, intent_score, config
    ):
        return "Low / Unqualified", "No Sales Action", "Partnership inquiry without clear customer/revenue fit"

    if total_score >= 8 and (
        has_strong_project_or_revenue_intent(normalized_inquiry, project_description, context_score, intent_score, config)
        or has_sales_engagement_need(normalized_inquiry, intent_score, context_score)
    ) and context_score == 3 and intent_score >= 3 and data_score >= 2:
        return "High / Sales Ready", "Sales", "Meets high-score qualification threshold"

    if (4 <= total_score <= 7) or (
        total_score >= 4
        and has_strong_project_or_revenue_intent(normalized_inquiry, project_description, context_score, intent_score, config)
    ):
        return "Medium / BDR Pre-Qualify", "BDR", "Needs BDR pre-qualification follow-up"

    if total_score >= 4 and icp_score >= 3 and intent_score <= 2:
        return "Medium / BDR Pre-Qualify", "BDR", "Needs BDR pre-qualification follow-up"

    return "Low / Unqualified", "No Sales Action", "Low score under qualification threshold"


def next_step_for_route(route: str, location_clarification_required: bool = False, config=None) -> str:
    industry_name = norm_text((config or {}).get("industry_name"))
    if location_clarification_required:
        return (
            "Confirm project location so this can be routed to the correct sales territory, "
            "then clarify scope, timeline, and requested materials."
        )
    if route == "Sales":
        if industry_name == "saas":
            return "Route with use case, buying context, and complete immediate sales follow-up."
        return "Route with project context and complete immediate outreach."
    if route == "BDR":
        if industry_name == "saas":
            return "BDR should follow up to clarify use case, buying timeline, current stack, decision role, or demo/pricing urgency."
        return "BDR should follow up to clarify project scope, timeline, materials, decision-maker role, or urgency."
    if route == "Support / Technical / Customer Service":
        return "Route to the appropriate support team. Do not count as sales-qualified unless new project or revenue intent is confirmed."
    if route == "No Sales Action":
        return "Deprioritize for sales and mark unqualified unless new information is provided."
    return "Disqualify and document the reason."


def compute_confidence(
    lead_category: str,
    intent_score: int,
    context_score: int,
    data_score: int,
    hard_fail: bool,
    missing_identity: bool,
    location_clarification_required: bool,
):
    if lead_category in {"Fail / Spam or Out of Region"} and hard_fail:
        return "High"
    if lead_category == "High / Sales Ready" and intent_score >= 3 and data_score >= 2:
        return "High"
    if location_clarification_required:
        return "Medium"
    if lead_category in {"Medium / BDR Pre-Qualify", "Support Redirect"}:
        return "Medium"
    if missing_identity and context_score == 0 and intent_score <= 1:
        return "Low"
    if lead_category in {"Low / Unqualified"} and (intent_score >= 2 or context_score >= 1):
        return "Low"
    return "Medium"


def derive_opportunity_timing(
    lead_category: str,
    recommended_route: str,
    inquiry_type: str,
    project_description: str,
    location_clarification_required: bool,
) -> str:
    combined_text = f"{norm_text(inquiry_type)} {norm_text(project_description)}"
    description_text = norm_text(project_description)

    has_immediate_signals = has_any_keyword(combined_text, IMMEDIATE_SIGNAL_KEYWORDS)
    has_future_signals = has_any_keyword(description_text, FUTURE_SIGNAL_KEYWORDS)
    has_future_blocking_immediate_signals = has_any_keyword(description_text, FUTURE_BLOCKING_IMMEDIATE_KEYWORDS)

    if lead_category in {"Low / Unqualified", "Fail / Spam or Out of Region"}:
        return "Not Opportunity"
    if lead_category == "Support Redirect":
        return "Support Redirect"
    if location_clarification_required and lead_category != "High / Sales Ready":
        return "Future"
    if (
        recommended_route == "Sales"
        and lead_category == "High / Sales Ready"
        and has_immediate_signals
    ):
        return "Immediate"
    if (
        lead_category in {"High / Sales Ready", "Medium / BDR Pre-Qualify"}
        and recommended_route in {"Sales", "BDR"}
        and has_future_signals
        and not has_future_blocking_immediate_signals
    ):
        return "Future"
    return "Needs Clarification"


def analyze_row(row: pd.Series, config) -> pd.Series:
    icp_score, icp_reason = score_icp_fit(row.get("job_title"), row.get("company_name"), config)
    context_score, context_reason = score_context_level(row.get("project_intent_flag"), row.get("project_description"), config)
    intent_score, intent_reason = score_intent_strength(
        row.get("inquiry_type"), row.get("project_description"), row.get("project_intent_flag"), config
    )
    data_score, data_reason = score_data_quality(row.get("email"), row.get("company_name"), row.get("phone_number"))
    project_location_display, location_reason, location_clarification_required = evaluate_project_location_context(
        row,
        config,
        context_score,
        intent_score,
    )

    total_score = icp_score + context_score + intent_score + data_score

    homeowner_fail = "homeowner" in norm_text(row.get("job_title")) and not is_commercial_company(row.get("company_name"))
    missing_identity = has_missing_usable_identity(row.get("email"), row.get("company_name"), row.get("phone_number"))
    spam_or_invalid = contains_spam_signals(row, config) or (
        missing_identity and context_score == 0 and intent_score == 0 and norm_text(row.get("project_description")) == ""
    )
    hard_fail = homeowner_fail or norm_text(row.get("country")) not in set(config["supported_countries"]) or spam_or_invalid

    lead_category, recommended_route, override_reason = classify_lead(
        total_score,
        row.get("country"),
        row.get("inquiry_type"),
        row.get("project_description"),
        icp_score,
        context_score,
        intent_score,
        data_score,
        homeowner_fail,
        spam_or_invalid,
        location_clarification_required,
        config,
    )

    reasoning = (
        f"ICP: {icp_reason} ({icp_score:+d}); "
        f"Context: {context_reason} ({context_score:+d}); "
        f"Intent: {intent_reason} ({intent_score:+d}); "
        f"Data: {data_reason} ({data_score:+d}); "
        f"Location: {location_reason}; "
        f"Summary: {override_reason}."
    )
    score_breakdown = (
        f"ICP={icp_score}|Context={context_score}|Intent={intent_score}|Data={data_score}|"
        f"Location={'Present' if project_location_display else ('Needed' if location_clarification_required else 'N/A')}"
    )
    confidence = compute_confidence(
        lead_category,
        intent_score,
        context_score,
        data_score,
        hard_fail,
        missing_identity,
        location_clarification_required,
    )
    opportunity_timing = derive_opportunity_timing(
        lead_category,
        recommended_route,
        row.get("inquiry_type"),
        row.get("project_description"),
        location_clarification_required,
    )

    row["lead_score"] = total_score
    row["lead_category"] = lead_category
    row["recommended_route"] = recommended_route
    row["opportunity_timing"] = opportunity_timing
    row["reasoning"] = reasoning
    row["next_step"] = next_step_for_route(recommended_route, location_clarification_required, config)
    row["score_breakdown"] = score_breakdown
    row["confidence"] = confidence
    row["project_location_display"] = project_location_display
    row["location_routing_note"] = "Project location needed before routing." if location_clarification_required else ""
    return row


def ensure_columns(df: pd.DataFrame, required_columns):
    for col in required_columns:
        if col not in df.columns:
            df[col] = ""
    return df


def print_summary(df: pd.DataFrame):
    print("\nLead Category Summary")
    print("-" * 24)
    print(df["lead_category"].value_counts(dropna=False).to_string())

    print("\nRecommended Route Summary")
    print("-" * 27)
    print(df["recommended_route"].value_counts(dropna=False).to_string())


def parse_args():
    parser = argparse.ArgumentParser(description="Lead quality analyzer with profile-based ICP configs")
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT_FILE, help="Path to input CSV")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT_FILE, help="Path to output CSV")
    parser.add_argument(
        "--top",
        type=int,
        default=None,
        help="Print the top N leads sorted by lead_score descending after scoring",
    )
    parser.add_argument(
        "--profile",
        choices=sorted(PROFILE_CONFIGS.keys()),
        default=DEFAULT_PROFILE,
        help="ICP profile to use for scoring",
    )
    return parser.parse_args()


def main():
    args = parse_args()
    config = PROFILE_CONFIGS[args.profile]

    required_columns = [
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

    if not args.input.exists():
        raise FileNotFoundError(f"Input file not found: {args.input}")

    leads_df = pd.read_csv(args.input)
    leads_df = ensure_columns(leads_df, required_columns)

    scored_df = leads_df.apply(lambda row: analyze_row(row, config), axis=1)
    scored_df.to_csv(args.output, index=False)

    print(f"Profile: {args.profile}")
    print(f"Processed {len(scored_df)} leads.")
    print(f"Output written to: {args.output}")

    if args.top is not None:
        top_n = max(args.top, 0)
        top_df = scored_df.sort_values(by="lead_score", ascending=False).head(top_n)
        print(f"\nTop {top_n} Leads")
        print("-" * 14)
        print(
            top_df[["first_name", "company_name", "lead_score", "lead_category", "recommended_route"]].to_string(
                index=False
            )
        )

    print_summary(scored_df)


if __name__ == "__main__":
    main()
