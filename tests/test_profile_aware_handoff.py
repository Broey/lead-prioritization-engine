import pandas as pd

from backend.lead_engine import call_plan_sections, score_demo


def test_construction_keeps_sales_qualified_separate_from_handoff_ready():
    data = score_demo("construction")
    summary = data["summary"]

    assert summary["sales_qualified"] == summary["call_now"]
    assert summary["handoff_ready"] < summary["sales_qualified"]
    assert summary["needs_enrichment_before_handoff"] == summary["sales_qualified"] - summary["handoff_ready"]

    incomplete_sales_leads = [
        lead for lead in data["call_now"] if lead.get("missing_handoff_fields_display")
    ]
    assert incomplete_sales_leads
    assert any("Project Location" in lead["missing_handoff_fields_display"] for lead in incomplete_sales_leads)
    assert data["profile_ui"]["labels"]["key_routing_detail"] == "Project Location"


def test_saas_handoff_ready_does_not_require_project_location():
    data = score_demo("saas")
    summary = data["summary"]

    assert summary["sales_qualified"] == summary["call_now"]
    assert summary["sales_qualified"] > 0
    assert summary["handoff_ready"] > 0
    assert summary["project_location_captured"] == 0
    assert summary["handoff_ready"] == summary["sales_qualified"]
    assert summary["needs_enrichment_before_handoff"] == 0
    assert data["profile_ui"]["labels"]["key_routing_detail"] == "Key Routing Detail"

    assert all(
        "Project Location" not in (lead.get("missing_handoff_fields_display") or "")
        for lead in data["call_now"]
    )


def test_call_plan_separates_handoff_ready_from_enrichment_and_review():
    data = score_demo("construction")
    sections = call_plan_sections(pd.DataFrame.from_records(data["full_worklist"]))
    rows = sections["bdr_handoff"]

    handoff_ready = [row for row in rows if row.get("handoff_ready")]
    needs_enrichment = [row for row in rows if row.get("needs_enrichment_before_handoff")]
    needs_review = [row for row in rows if row.get("routing_bucket") == "Needs Follow-Up"]

    assert len(handoff_ready) == 12
    assert len(needs_enrichment) == 3
    assert len(needs_review) == 11


def test_handoff_output_uses_plain_language_not_scoring_debug():
    construction = score_demo("construction")
    construction_sections = call_plan_sections(pd.DataFrame.from_records(construction["full_worklist"]))
    construction_rows = construction_sections["bdr_handoff"]

    assert any(row.get("handoff_reason") for row in construction_rows if row.get("handoff_ready"))
    assert all("(+" not in (row.get("handoff_reason") or "") for row in construction_rows)
    assert all("Location not used for this profile" not in (row.get("handoff_reason") or "") for row in construction_rows)
    assert all("Location not used for this profile" not in (row.get("review_reason") or "") for row in construction_rows)

    saas = score_demo("saas")
    saas_sections = call_plan_sections(pd.DataFrame.from_records(saas["full_worklist"]))
    saas_rows = saas_sections["bdr_handoff"]

    assert all("Location not used for this profile" not in (row.get("handoff_reason") or "") for row in saas_rows)
    assert all("(+" not in (row.get("handoff_reason") or "") for row in saas_rows)
