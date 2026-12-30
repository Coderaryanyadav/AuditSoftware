"""Pydantic request schemas for Observations (OBS), Actions (ACT), and RCA APIs."""
from __future__ import annotations

from datetime import date

from pydantic import BaseModel, EmailStr


class ObservationCreateIn(BaseModel):
    audit_id: int
    scope_risk_id: int | None = None
    title: str
    criteria_condition: str
    recommendation: str
    severity: str
    is_repeat_finding: bool = False
    observation_owner_email: EmailStr
    raising_workpaper_url: str


class ActionCreateIn(BaseModel):
    action_description: str
    action_owner_email: EmailStr
    department: str
    target_date: date


class ActionUpdateIn(BaseModel):
    status: str
    management_comments: str | None = None
    closure_evidence_url: str | None = None
    closure_workpaper_url: str | None = None


class RcaCreateIn(BaseModel):
    category: str
    why_summary: str


class OwnershipDecisionIn(BaseModel):
    decision: str
    reason: str | None = None


class ActionRejectIn(BaseModel):
    reason: str
    comments: str | None = None
