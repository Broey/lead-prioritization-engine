from __future__ import annotations

from typing import Any

from .lead_engine import call_plan_sections, generate_call_report, scored_dataframe_from_records


def build_call_plan(records: list[dict[str, Any]]) -> dict[str, Any]:
    scored_df = scored_dataframe_from_records(records)
    return {
        "sections": call_plan_sections(scored_df),
        "text": generate_call_report(scored_df),
    }
