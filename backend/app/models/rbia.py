from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    CHAR,
    BigInteger,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.core.time_utils import utc_now


class CustomFieldDefinition(Base):
    __tablename__ = "custom_field_definitions"
    __table_args__ = (
        UniqueConstraint("target_module", "field_key", name="uq_cfd_module_key"),
        CheckConstraint("target_module IN ('ENT','AUD','OBS')", name="ck_cfd_module"),
        CheckConstraint("field_type IN ('TEXT','NUMBER','DROPDOWN','DATE','FILE')", name="ck_cfd_type"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    target_module: Mapped[str] = mapped_column(CHAR(3), nullable=False)
    field_key: Mapped[str] = mapped_column(String(80), nullable=False)
    label: Mapped[str] = mapped_column(String(160), nullable=False)
    field_type: Mapped[str] = mapped_column(String(20), nullable=False)
    options_json: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    is_required: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)


class AuditEntity(Base):
    __tablename__ = "audit_entities"
    __table_args__ = (
        CheckConstraint("display_id ~ '^ENT-[0-9]{4}-[0-9]{9}$'", name="ck_entities_did"),
        CheckConstraint(
            "entity_type IN ('HO_DEPT','BRANCH','REGIONAL_OFFICE','IT_SYSTEM','PRODUCT','OUTSOURCED_BC_VENDOR')",
            name="ck_entities_type",
        ),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    display_id: Mapped[str] = mapped_column(CHAR(18), nullable=False, unique=True, index=True)
    entity_name: Mapped[str] = mapped_column(String(240), nullable=False)
    entity_type: Mapped[str] = mapped_column(String(40), nullable=False)
    parent_entity_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("audit_entities.id"), nullable=True)
    business_activity: Mapped[str] = mapped_column(Text, nullable=False)
    department_head_email: Mapped[str] = mapped_column(String(320), nullable=False)
    is_fraud_prone: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_aml_cft: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_critical_it: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_new_business_line: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_outsourced: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    last_closed_audit_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    disable_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    disable_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    custom_data: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    created_at_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)


class RbiPara22Catalog(Base):
    """Reference catalog of the 9 mandatory RBI Paragraph 22 parameters (seeded with blank weights)."""
    __tablename__ = "rbi_para22_catalog"

    param_number: Mapped[int] = mapped_column(Integer, primary_key=True)
    parameter_name: Mapped[str] = mapped_column(String(240), nullable=False)
    rbi_reference: Mapped[str] = mapped_column(String(40), nullable=False)
    default_axis: Mapped[str] = mapped_column(String(16), nullable=False)
    default_scoring_mode: Mapped[str] = mapped_column(String(24), nullable=False)
    default_weightage_pct: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False, default=Decimal("0.00"))


class RbiaMethodology(Base):
    __tablename__ = "rbia_methodologies"
    __table_args__ = (
        CheckConstraint("display_id ~ '^MTH-[0-9]{4}-[0-9]{9}$'", name="ck_mth_did"),
        CheckConstraint(
            "status IN ('DRAFT','HIA_REVIEWED','ACB_APPROVED_LOCKED','ARCHIVED')",
            name="ck_mth_status",
        ),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    display_id: Mapped[str] = mapped_column(CHAR(18), nullable=False, unique=True, index=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="DRAFT")
    cutoff_low_max: Mapped[Decimal] = mapped_column(Numeric(4, 2), nullable=False, default=Decimal("1.66"))
    cutoff_medium_max: Mapped[Decimal] = mapped_column(Numeric(4, 2), nullable=False, default=Decimal("2.33"))
    acb_resolution_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    acb_reference_number: Mapped[str | None] = mapped_column(String(120), nullable=True)
    acb_minutes_pdf_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    acb_minutes_sha256: Mapped[str | None] = mapped_column(String(64), nullable=True)
    locked_at_utc: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)


class MethodologyParameter(Base):
    __tablename__ = "methodology_parameters"
    __table_args__ = (
        CheckConstraint("axis IN ('INHERENT','CONTROL','SPLIT')", name="ck_mp_axis"),
        CheckConstraint("scoring_mode IN ('QUANTITATIVE_BAND','BINARY_CHECKLIST')", name="ck_mp_mode"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    methodology_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("rbia_methodologies.id", ondelete="CASCADE"), nullable=False)
    param_number: Mapped[int] = mapped_column(Integer, nullable=False)
    parameter_name: Mapped[str] = mapped_column(String(240), nullable=False)
    rbi_reference: Mapped[str | None] = mapped_column(String(60), nullable=True)
    axis: Mapped[str] = mapped_column(String(16), nullable=False)
    scoring_mode: Mapped[str] = mapped_column(String(24), nullable=False)
    weightage_pct: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False, default=Decimal("0.00"))
    band_criteria_json: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)


class EntityRiskAssessment(Base):
    __tablename__ = "entity_risk_assessments"
    __table_args__ = (
        CheckConstraint("display_id ~ '^ERA-[0-9]{4}-[0-9]{9}$'", name="ck_era_did"),
        CheckConstraint("matrix_cell IN ('A','B','C','D','E','F','G','H','I')", name="ck_era_cell"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    display_id: Mapped[str] = mapped_column(CHAR(18), nullable=False, unique=True, index=True)
    entity_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("audit_entities.id"), nullable=False)
    methodology_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("rbia_methodologies.id"), nullable=False)
    financial_year: Mapped[str] = mapped_column(String(12), nullable=False)
    inherent_numeric_score: Mapped[Decimal] = mapped_column(Numeric(4, 2), nullable=False)
    control_numeric_score: Mapped[Decimal] = mapped_column(Numeric(4, 2), nullable=False)
    inherent_rating: Mapped[str] = mapped_column(CHAR(1), nullable=False)
    control_rating: Mapped[str] = mapped_column(CHAR(1), nullable=False)
    matrix_cell: Mapped[str] = mapped_column(CHAR(1), nullable=False)
    composite_rating: Mapped[str] = mapped_column(String(2), nullable=False)
    inherent_trend: Mapped[str] = mapped_column(String(16), nullable=False, default="New / Baseline")
    control_trend: Mapped[str] = mapped_column(String(16), nullable=False, default="New / Baseline")
    escalated_to_cell_c: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    mandatory_100_pct_testing: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    last_audited_quarter: Mapped[str | None] = mapped_column(String(2), nullable=True)
    next_scheduled_quarter: Mapped[str | None] = mapped_column(String(40), nullable=True)
    parameter_inputs_json: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    is_hia_override: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    override_justification: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)


class AnnualAuditPlan(Base):
    __tablename__ = "annual_audit_plans"
    __table_args__ = (
        CheckConstraint("display_id ~ '^PLN-[0-9]{4}-[0-9]{9}$'", name="ck_pln_did"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    display_id: Mapped[str] = mapped_column(CHAR(18), nullable=False, unique=True, index=True)
    financial_year: Mapped[str] = mapped_column(String(12), nullable=False)
    entity_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("audit_entities.id"), nullable=False)
    era_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("entity_risk_assessments.id"), nullable=False)
    cycle_months: Mapped[int] = mapped_column(Integer, nullable=False)
    next_audit_due: Mapped[date | None] = mapped_column(Date, nullable=True)
    planned_quarter: Mapped[str] = mapped_column(String(8), nullable=False)
    plan_tier: Mapped[str] = mapped_column(String(16), nullable=False)
    mandatory_100_pct_testing: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_surprise_check: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="PLANNED")


class Audit(Base):
    __tablename__ = "audits"
    __table_args__ = (
        CheckConstraint("display_id ~ '^AUD-[0-9]{4}-[0-9]{9}$'", name="ck_aud_did"),
        CheckConstraint("status IN ('SCOPING','FIELDWORK','REPORTING','FINALIZED')", name="ck_aud_status"),
        CheckConstraint("report_rating IS NULL OR report_rating IN ('H','M','L')", name="ck_aud_rating_hml"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    display_id: Mapped[str] = mapped_column(CHAR(18), nullable=False, unique=True, index=True)
    entity_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("audit_entities.id"), nullable=False)
    plan_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("annual_audit_plans.id"), nullable=True)
    audit_title: Mapped[str] = mapped_column(String(240), nullable=False)
    composite_risk_rating: Mapped[str | None] = mapped_column(String(2), nullable=True)
    mandatory_100_pct_testing: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    audit_spoc_email: Mapped[str] = mapped_column(String(320), nullable=False)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="SCOPING")
    control_health_score: Mapped[Decimal | None] = mapped_column(Numeric(5, 2), nullable=True)
    report_rating: Mapped[str | None] = mapped_column(CHAR(1), nullable=True)
    start_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    target_end_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    finalized_at_utc: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    custom_data: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    created_at_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)


class AuditScopeRisk(Base):
    __tablename__ = "audit_scope_risks"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    audit_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("audits.id", ondelete="CASCADE"), nullable=False)
    risk_display_id: Mapped[str] = mapped_column(CHAR(18), nullable=False)
    risk_title: Mapped[str] = mapped_column(String(240), nullable=False)
    inherent_magnitude: Mapped[int] = mapped_column(Integer, nullable=False)
    inherent_frequency: Mapped[int] = mapped_column(Integer, nullable=False)
    inherent_risk_score: Mapped[int] = mapped_column(Integer, nullable=False)
    inherent_matrix_cell: Mapped[str] = mapped_column(String(2), nullable=False)
    residual_magnitude: Mapped[int | None] = mapped_column(Integer, nullable=True)
    residual_frequency: Mapped[int | None] = mapped_column(Integer, nullable=True)
    residual_risk_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    residual_matrix_cell: Mapped[str | None] = mapped_column(String(2), nullable=True)
    control_effectiveness: Mapped[str | None] = mapped_column(String(24), nullable=True)
    manager_signed_off: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    manager_signed_off_by: Mapped[str | None] = mapped_column(String(320), nullable=True)


class Observation(Base):
    __tablename__ = "observations"
    __table_args__ = (
        CheckConstraint("display_id ~ '^OBS-[0-9]{4}-[0-9]{9}$'", name="ck_obs_did"),
        CheckConstraint("severity IN ('H','M','L')", name="ck_obs_severity_hml"),
        CheckConstraint(
            "status IN ('OPEN','IN_PROGRESS','IN_REMEDIATION','PENDING_VERIFICATION','VERIFIED_CLOSED')",
            name="ck_obs_status",
        ),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    display_id: Mapped[str] = mapped_column(CHAR(18), nullable=False, unique=True, index=True)
    audit_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("audits.id"), nullable=False)
    scope_risk_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("audit_scope_risks.id"), nullable=True)
    title: Mapped[str] = mapped_column(String(240), nullable=False)
    criteria_condition: Mapped[str] = mapped_column(Text, nullable=False)
    recommendation: Mapped[str] = mapped_column(Text, nullable=False)
    severity: Mapped[str] = mapped_column(CHAR(1), nullable=False)
    is_repeat_finding: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    observation_owner_email: Mapped[str] = mapped_column(String(320), nullable=False)
    ownership_status: Mapped[str] = mapped_column(String(32), nullable=False, default="PENDING")
    raising_workpaper_url: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(28), nullable=False, default="OPEN")
    due_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    extension_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    custom_data: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    issued_at_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)


class ActionPlan(Base):
    __tablename__ = "action_plans"
    __table_args__ = (
        CheckConstraint("display_id ~ '^ACT-[0-9]{4}-[0-9]{9}$'", name="ck_act_did"),
        CheckConstraint(
            "status IN ('OPEN','SUBMITTED_FOR_VERIFICATION','VERIFIED_CLOSED','REOPENED')",
            name="ck_act_status",
        ),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    display_id: Mapped[str] = mapped_column(CHAR(18), nullable=False, unique=True, index=True)
    observation_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("observations.id", ondelete="CASCADE"), nullable=False)
    action_description: Mapped[str] = mapped_column(Text, nullable=False)
    action_owner_email: Mapped[str] = mapped_column(String(320), nullable=False)
    department: Mapped[str] = mapped_column(String(120), nullable=False)
    target_date: Mapped[date] = mapped_column(Date, nullable=False)
    management_comments: Mapped[str | None] = mapped_column(Text, nullable=True)
    closure_evidence_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    closure_workpaper_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="OPEN")


class DashboardLayout(Base):
    __tablename__ = "dashboard_layouts"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    display_id: Mapped[str] = mapped_column(CHAR(18), nullable=False, unique=True)
    user_email: Mapped[str | None] = mapped_column(String(320), nullable=True, index=True)
    tab_key: Mapped[str] = mapped_column(String(10), nullable=False)
    is_official_default: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    layout_json: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    updated_at_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)


class V10MethodologyConfig(Base):
    """Single-source-of-truth PostgreSQL store for dynamic v10 thresholds, weights, cutoffs, and matrix."""

    __tablename__ = "v10_methodology_configs"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    config_key: Mapped[str] = mapped_column(String(40), nullable=False, unique=True)
    config_json: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    updated_by_email: Mapped[str | None] = mapped_column(String(320), nullable=True)
    updated_at_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)


class AuditScheduleOverride(Base):
    """Normalized per-FY scheduling override (e.g., Deferred / manual override) replacing JSONB custom_data maps."""

    __tablename__ = "audit_schedule_overrides"
    __table_args__ = (
        CheckConstraint(
            "status IN ('Planned','In Progress','Completed','Deferred')",
            name="ck_schedule_override_status",
        ),
        UniqueConstraint("entity_id", "financial_year", name="uq_schedule_override_ent_fy"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    entity_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("audit_entities.id", ondelete="CASCADE"), nullable=False, index=True)
    financial_year: Mapped[str] = mapped_column(String(10), nullable=False)
    status: Mapped[str] = mapped_column(String(24), nullable=False)
    updated_by_email: Mapped[str | None] = mapped_column(String(320), nullable=True)
    updated_at_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)
