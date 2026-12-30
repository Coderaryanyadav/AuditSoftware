"""Pydantic request schemas for v2.1 Zero-Stall, KNF, Blocker-Shift & KRA APIs."""
from __future__ import annotations

from decimal import Decimal

from pydantic import BaseModel, EmailStr, Field


class KickoffCreateIn(BaseModel):
    audit_id: int
    dept_head_email: EmailStr


class KickoffRespondIn(BaseModel):
    primary_spoc_email: EmailStr
    co_spoc_email: EmailStr | None = None
    risk_owner_email: EmailStr | None = None
    control_owner_email: EmailStr | None = None


class WrongTagIn(BaseModel):
    reason: str = Field(..., min_length=5, max_length=1000)


class BlockerCreateIn(BaseModel):
    target_module: str = Field(..., pattern="^(IND|OBS|ACT)$")
    target_record_id: str = Field(..., min_length=5, max_length=18)
    blocking_dept_head_email: EmailStr
    reason: str = Field(..., min_length=5, max_length=2000)


class KraComputeIn(BaseModel):
    financial_year: str = Field(..., min_length=7, max_length=12)
    quarter: str = Field(..., pattern="^Q[1-4]$")
    owner_email: EmailStr
    role_bucket: str = Field(..., min_length=2, max_length=32)
    tat_delay_deduction: Decimal = Decimal("0.00")
    design_gap_deduction: Decimal = Decimal("0.00")
    operating_gap_deduction: Decimal = Decimal("0.00")
    data_quality_deduction: Decimal = Decimal("0.00")
    cosmetic_closure_deduction: Decimal = Decimal("0.00")
