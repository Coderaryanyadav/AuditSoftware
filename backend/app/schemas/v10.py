"""Pydantic request schemas for the 4-sheet Audit Universe Workbook API."""
from __future__ import annotations

from decimal import Decimal

from pydantic import BaseModel, Field

from app.core.v10_engine import DEFAULT_ACTIVE_FY


class UniverseUpdatePayload(BaseModel):
    entity_name: str | None = Field(default=None, min_length=2, max_length=240)
    discovery_fy: str | None = None
    p8: int | None = Field(default=None, ge=1, le=3)
    p2: int | None = Field(default=None, ge=1, le=3)
    p6: int | None = Field(default=None, ge=1, le=3)
    p3: int | None = Field(default=None, ge=1, le=3)
    p9: int | None = Field(default=None, ge=1, le=3)
    p1: int | None = Field(default=None, ge=1, le=3)
    p4: int | None = Field(default=None, ge=1, le=3)
    p5: int | None = Field(default=None, ge=1, le=3)
    p7: int | None = Field(default=None, ge=1, le=3)
    prior_inh: str | None = None
    prior_ctl: str | None = None
    target_qtr: str | None = None
    execution_status: str | None = None
    disable_date: str | None = None
    disable_reason: str | None = None
    entry_date: str | None = None
    lifecycle_remarks: str | None = Field(default=None, max_length=1000)


class UniverseCreatePayload(BaseModel):
    entity_name: str = Field(min_length=2, max_length=240)
    entity_type: str = Field(default="IT_SYSTEM")
    discovery_fy: str = Field(default=DEFAULT_ACTIVE_FY)
    p8: int = Field(default=2, ge=1, le=3)
    p2: int = Field(default=2, ge=1, le=3)
    p6: int = Field(default=2, ge=1, le=3)
    p3: int = Field(default=2, ge=1, le=3)
    p9: int = Field(default=2, ge=1, le=3)
    p1: int = Field(default=2, ge=1, le=3)
    p4: int = Field(default=2, ge=1, le=3)
    p5: int = Field(default=2, ge=1, le=3)
    p7: int = Field(default=2, ge=1, le=3)
    target_qtr: str = Field(default="Q1")
    execution_status: str = Field(default="Planned")
    entry_date: str | None = None


class LedgerStatusPayload(BaseModel):
    execution_status: str


class MethodologyParamPayload(BaseModel):
    param_number: int
    parameter: str = Field(min_length=1, max_length=200)
    weight_num: Decimal = Field(ge=Decimal("0"), le=Decimal("100"))
    score_1: str = Field(min_length=1, max_length=500)
    score_2: str = Field(min_length=1, max_length=500)
    score_3: str = Field(min_length=1, max_length=500)


class MatrixCellPayload(BaseModel):
    inherent: str
    control: str
    code: str
    label: str = Field(min_length=1, max_length=120)
    cycle_months: int


class MethodologyUpdatePayload(BaseModel):
    table_1a: list[MethodologyParamPayload]
    table_1b: list[MethodologyParamPayload]
    cutoff_low_max: Decimal = Field(ge=Decimal("1.00"), le=Decimal("2.98"))
    cutoff_medium_max: Decimal = Field(ge=Decimal("1.01"), le=Decimal("2.99"))
    matrix_cells: dict[str, MatrixCellPayload]
