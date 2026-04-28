from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class BusinessAssumptions(BaseModel):
    prep_minutes: int | None = Field(default=None, ge=0)
    call_minutes: int | None = Field(default=None, ge=0)
    admin_minutes: int | None = Field(default=None, ge=0)
    avg_sqft: float | None = Field(default=None, ge=0)
    price_per_sqft: float | None = Field(default=None, ge=0)
    avg_deal_value: float | None = Field(default=None, ge=0)
    estimated_win_rate: float | None = Field(default=None, ge=0, le=1)
    estimated_batches_per_week: int | None = Field(default=None, ge=1)

    def clean(self) -> dict[str, Any]:
        return self.model_dump(exclude_none=True)


class CallPlanRequest(BaseModel):
    full_worklist: list[dict[str, Any]]


class ExportRequest(BaseModel):
    full_worklist: list[dict[str, Any]]
    profile: str = "construction"
