"""Pydantic request schemas for Master Universes, Crosswalk, and Ingestion APIs."""
from __future__ import annotations

from pydantic import BaseModel, EmailStr, Field


class CauseIn(BaseModel):
    title: str = Field(min_length=2, max_length=240)
    description: str | None = Field(default=None, max_length=2000)
    category: str = Field(min_length=2, max_length=32)


class RiskIn(BaseModel):
    cause_id: int | None = None
    risk_event: str = Field(min_length=2, max_length=500)
    potential_consequence: str = Field(min_length=2, max_length=500)


class ControlIn(BaseModel):
    cause_id: int | None = None
    risk_id: int | None = None
    control_title: str = Field(min_length=2, max_length=240)
    control_description: str = Field(min_length=2, max_length=2000)
    control_type: str = "PREVENTIVE"
    automation_level: str = "MANUAL"
    default_control_owner_email: EmailStr | None = None


class IndentTemplateIn(BaseModel):
    control_id: int
    title: str = Field(min_length=2, max_length=240)
    request_description: str = Field(min_length=2, max_length=2000)


class ChecklistTemplateIn(BaseModel):
    control_id: int
    step_title: str = Field(min_length=2, max_length=240)
    test_procedure: str = Field(min_length=2, max_length=2000)
    test_type: str = "TOE"


class StandardClauseIn(BaseModel):
    framework_name: str
    version: str = "2026"
    clause_number: str
    clause_title: str
    requirement_text: str


class MappingIn(BaseModel):
    control_id: int
    standard_clause_id: int


class StagingEditIn(BaseModel):
    draft_crcic_json: dict


class StagingStatusIn(BaseModel):
    status: str = Field(pattern="^(MARKED_NA|MERGED_EXISTING|AI_DRAFT)$")


class BulkStagingIn(BaseModel):
    item_ids: list[int] = Field(min_length=1, max_length=60)
    status: str | None = Field(default=None, pattern="^(MARKED_NA|MERGED_EXISTING|AI_DRAFT)$")
