from __future__ import annotations

from typing import Annotated

from fastapi import FastAPI, File, Form, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response

from .call_plan import build_call_plan
from .lead_engine import (
    build_score_response,
    default_assumptions,
    read_uploaded_bytes,
    score_demo,
    score_leads,
    scored_dataframe_from_records,
    validate_profile,
)
from .schemas import BusinessAssumptions, CallPlanRequest, ExportRequest


app = FastAPI(title="BDR Lead Prioritization Engine API")

ENRICHED_FRONTEND_FIELDS = {
    "id",
    "rank",
    "name",
    "company",
    "title",
    "score",
    "score_label",
    "route_label",
    "operator_path",
    "why",
    "why_short",
    "call_angle",
}

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/demo")
def demo(profile: str = Query(default="construction")) -> dict:
    try:
        return score_demo(validate_profile(profile))
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/score")
async def score(
    profile: Annotated[str, Form()] = "construction",
    prep_minutes: Annotated[int | None, Form()] = None,
    call_minutes: Annotated[int | None, Form()] = None,
    admin_minutes: Annotated[int | None, Form()] = None,
    avg_sqft: Annotated[float | None, Form()] = None,
    price_per_sqft: Annotated[float | None, Form()] = None,
    avg_deal_value: Annotated[float | None, Form()] = None,
    estimated_win_rate: Annotated[float | None, Form()] = None,
    estimated_batches_per_week: Annotated[int | None, Form()] = None,
    file: UploadFile | None = File(default=None),
) -> dict:
    try:
        validate_profile(profile)
        assumptions = BusinessAssumptions(
            prep_minutes=prep_minutes,
            call_minutes=call_minutes,
            admin_minutes=admin_minutes,
            avg_sqft=avg_sqft,
            price_per_sqft=price_per_sqft,
            avg_deal_value=avg_deal_value,
            estimated_win_rate=estimated_win_rate,
            estimated_batches_per_week=estimated_batches_per_week,
        ).clean()

        if file is None:
            return score_demo(profile, assumptions)

        content = await file.read()
        source_df = read_uploaded_bytes(file.filename or "uploaded.csv", content)
        scored_df = score_leads(source_df, profile)
        return build_score_response(
            scored_df,
            profile,
            assumptions,
            source_label=f"Uploaded file: {file.filename}",
            using_demo_data=False,
        )
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/call-plan")
def call_plan(request: CallPlanRequest) -> dict:
    try:
        return build_call_plan(request.full_worklist)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/export")
def export(request: ExportRequest) -> Response:
    try:
        validate_profile(request.profile)
        scored_df = scored_dataframe_from_records(request.full_worklist)
        scored_df = scored_df.drop(
            columns=[col for col in ENRICHED_FRONTEND_FIELDS if col in scored_df.columns],
            errors="ignore",
        )
        csv_text = scored_df.to_csv(index=False)
        return Response(
            content=csv_text,
            media_type="text/csv",
            headers={"Content-Disposition": f'attachment; filename="scored_leads_{request.profile}.csv"'},
        )
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/assumptions")
def assumptions(profile: str = Query(default="construction")) -> dict:
    try:
        return default_assumptions(validate_profile(profile))
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
