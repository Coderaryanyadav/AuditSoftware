"""Chapter V (Sections A-Z) Cybersecurity Risk, Cause, Control & Audit Intelligence ORM models."""
from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    CHAR,
    BigInteger,
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Table,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.core.time_utils import utc_now

# Many-to-Many link tables with strict referential integrity
cyber_risk_causes = Table(
    "cyber_risk_causes",
    Base.metadata,
    Column("risk_id", BigInteger, ForeignKey("cyber_risks.id", ondelete="CASCADE"), primary_key=True),
    Column("cause_id", BigInteger, ForeignKey("cyber_causes.id", ondelete="CASCADE"), primary_key=True),
)

cyber_control_risks = Table(
    "cyber_control_risks",
    Base.metadata,
    Column("control_id", BigInteger, ForeignKey("cyber_controls.id", ondelete="CASCADE"), primary_key=True),
    Column("risk_id", BigInteger, ForeignKey("cyber_risks.id", ondelete="CASCADE"), primary_key=True),
)

cyber_control_causes = Table(
    "cyber_control_causes",
    Base.metadata,
    Column("control_id", BigInteger, ForeignKey("cyber_controls.id", ondelete="CASCADE"), primary_key=True),
    Column("cause_id", BigInteger, ForeignKey("cyber_causes.id", ondelete="CASCADE"), primary_key=True),
)


class CyberSeedRun(Base):
    __tablename__ = "cyber_seed_runs"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    seed_version: Mapped[str] = mapped_column(String(40), nullable=False, unique=True)
    dataset_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    stats_json: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    executed_at_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)


class CyberDomain(Base):
    __tablename__ = "cyber_domains"
    __table_args__ = (
        CheckConstraint("code ~ '^[A-Z]$'", name="ck_cyber_dom_code"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(CHAR(1), nullable=False, unique=True, index=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    section_ref: Mapped[str] = mapped_column(String(80), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    regulatory_status: Mapped[str] = mapped_column(String(40), nullable=False, default="REGULATORY_REVIEW_REQUIRED")
    is_reference_data: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    seed_version: Mapped[str] = mapped_column(String(40), nullable=False, default="1.0.0")
    created_at_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)


class CyberCause(Base):
    __tablename__ = "cyber_causes"
    __table_args__ = (
        CheckConstraint(
            "root_cause_category IN ('Human error','Process failure','Technology failure',"
            "'Configuration weakness','Governance failure','Third-party failure',"
            "'Physical security weakness','Environmental factors','Insider threats','External threats')",
            name="ck_cyber_cause_cat",
        ),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(24), nullable=False, unique=True, index=True)
    domain_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("cyber_domains.id", ondelete="RESTRICT"), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(280), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    root_cause_category: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    technical_explanation: Mapped[str] = mapped_column(Text, nullable=False)
    operational_explanation: Mapped[str] = mapped_column(Text, nullable=False)
    contributing_conditions: Mapped[str] = mapped_column(Text, nullable=False)
    applicable_asset_types: Mapped[str] = mapped_column(String(240), nullable=False)
    relevant_threat_scenarios: Mapped[str] = mapped_column(Text, nullable=False)
    source_reference: Mapped[str] = mapped_column(String(240), nullable=False)
    is_reference_data: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    seed_version: Mapped[str] = mapped_column(String(40), nullable=False, default="1.0.0")
    created_at_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)


class CyberRisk(Base):
    __tablename__ = "cyber_risks"
    __table_args__ = (
        CheckConstraint("likelihood IN (1,2,3)", name="ck_cyber_risk_like"),
        CheckConstraint("impact_severity IN (1,2,3)", name="ck_cyber_risk_imp"),
        CheckConstraint("inherent_rating_hml IN ('H','M','L')", name="ck_cyber_risk_hml"),
        CheckConstraint("matrix_cell IN ('P1','P2','P3','P4','P5','S1','S2','S3','S4')", name="ck_cyber_risk_cell"),
        CheckConstraint("residual_rating_hml IS NULL OR residual_rating_hml IN ('H','M','L')", name="ck_cyber_risk_res_hml"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(24), nullable=False, unique=True, index=True)
    domain_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("cyber_domains.id", ondelete="RESTRICT"), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(280), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    threat_actor: Mapped[str] = mapped_column(String(160), nullable=False)
    vulnerability_exploited: Mapped[str] = mapped_column(Text, nullable=False)
    attack_scenario: Mapped[str] = mapped_column(Text, nullable=False)
    affected_assets: Mapped[str] = mapped_column(String(240), nullable=False)
    confidentiality_impact: Mapped[str] = mapped_column(CHAR(1), nullable=False)
    integrity_impact: Mapped[str] = mapped_column(CHAR(1), nullable=False)
    availability_impact: Mapped[str] = mapped_column(CHAR(1), nullable=False)
    financial_impact: Mapped[str] = mapped_column(String(120), nullable=False)
    operational_impact: Mapped[str] = mapped_column(String(160), nullable=False)
    regulatory_impact: Mapped[str] = mapped_column(String(160), nullable=False)
    reputational_impact: Mapped[str] = mapped_column(String(160), nullable=False)
    likelihood: Mapped[int] = mapped_column(Integer, nullable=False)
    impact_severity: Mapped[int] = mapped_column(Integer, nullable=False)
    inherent_score: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    matrix_cell: Mapped[str] = mapped_column(String(2), nullable=False)
    inherent_rating_hml: Mapped[str] = mapped_column(CHAR(1), nullable=False, index=True)
    residual_score: Mapped[Decimal | None] = mapped_column(Numeric(5, 2), nullable=True)
    residual_rating_hml: Mapped[str | None] = mapped_column(CHAR(1), nullable=True)
    is_reference_data: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    seed_version: Mapped[str] = mapped_column(String(40), nullable=False, default="1.0.0")
    created_at_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)


class CyberControl(Base):
    __tablename__ = "cyber_controls"
    __table_args__ = (
        CheckConstraint("control_nature IN ('PREVENTIVE','DETECTIVE','CORRECTIVE')", name="ck_cyber_ctl_nature"),
        CheckConstraint("control_category IN ('ADMINISTRATIVE','TECHNICAL','PHYSICAL')", name="ck_cyber_ctl_cat"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(24), nullable=False, unique=True, index=True)
    domain_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("cyber_domains.id", ondelete="RESTRICT"), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(280), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    control_objective: Mapped[str] = mapped_column(Text, nullable=False)
    control_nature: Mapped[str] = mapped_column(String(16), nullable=False, index=True)
    control_category: Mapped[str] = mapped_column(String(16), nullable=False, index=True)
    implementation_guidance: Mapped[str] = mapped_column(Text, nullable=False)
    responsible_role: Mapped[str] = mapped_column(String(120), nullable=False)
    implementation_frequency: Mapped[str] = mapped_column(String(60), nullable=False)
    required_evidence: Mapped[str] = mapped_column(Text, nullable=False)
    testing_methodology: Mapped[str] = mapped_column(Text, nullable=False)
    expected_outcome: Mapped[str] = mapped_column(Text, nullable=False)
    effectiveness_criteria: Mapped[str] = mapped_column(Text, nullable=False)
    regulatory_reference: Mapped[str] = mapped_column(String(240), nullable=False)
    mapping_type: Mapped[str] = mapped_column(String(40), nullable=False, default="DERIVED_GUIDANCE")
    standards_map_json: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    is_reference_data: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    seed_version: Mapped[str] = mapped_column(String(40), nullable=False, default="1.0.0")
    created_at_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)


class CyberAuditFinding(Base):
    __tablename__ = "cyber_audit_findings"
    __table_args__ = (
        CheckConstraint("severity_hml IN ('H','M','L')", name="ck_cyber_fnd_hml"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(24), nullable=False, unique=True, index=True)
    domain_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("cyber_domains.id", ondelete="RESTRICT"), nullable=False, index=True)
    cause_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("cyber_causes.id", ondelete="RESTRICT"), nullable=False)
    risk_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("cyber_risks.id", ondelete="RESTRICT"), nullable=False)
    control_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("cyber_controls.id", ondelete="RESTRICT"), nullable=False)
    title: Mapped[str] = mapped_column(String(280), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    evidence_required: Mapped[str] = mapped_column(Text, nullable=False)
    detection_method: Mapped[str] = mapped_column(Text, nullable=False)
    expected_condition: Mapped[str] = mapped_column(Text, nullable=False)
    observed_condition_placeholder: Mapped[str] = mapped_column(Text, nullable=False)
    severity_hml: Mapped[str] = mapped_column(CHAR(1), nullable=False, index=True)
    audit_recommendation: Mapped[str] = mapped_column(Text, nullable=False)
    remediation_guidance: Mapped[str] = mapped_column(Text, nullable=False)
    is_scenario_indicator: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    seed_version: Mapped[str] = mapped_column(String(40), nullable=False, default="1.0.0")
    created_at_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)


class CyberChecklist(Base):
    __tablename__ = "cyber_checklists"
    __table_args__ = (
        CheckConstraint("mandatory_flag IN ('MANDATORY','OPTIONAL')", name="ck_cyber_chk_mand"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(24), nullable=False, unique=True, index=True)
    domain_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("cyber_domains.id", ondelete="RESTRICT"), nullable=False, index=True)
    control_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("cyber_controls.id", ondelete="RESTRICT"), nullable=False)
    risk_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("cyber_risks.id", ondelete="RESTRICT"), nullable=False)
    question: Mapped[str] = mapped_column(Text, nullable=False)
    audit_objective: Mapped[str] = mapped_column(Text, nullable=False)
    verification_procedure: Mapped[str] = mapped_column(Text, nullable=False)
    evidence_to_collect: Mapped[str] = mapped_column(Text, nullable=False)
    acceptance_criteria: Mapped[str] = mapped_column(Text, nullable=False)
    response_type: Mapped[str] = mapped_column(String(32), nullable=False, default="YES_NO_NA")
    applicable_frequency: Mapped[str] = mapped_column(String(60), nullable=False)
    mandatory_flag: Mapped[str] = mapped_column(String(12), nullable=False, default="MANDATORY")
    is_reference_data: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    seed_version: Mapped[str] = mapped_column(String(40), nullable=False, default="1.0.0")
    created_at_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)


class CyberChecklistResponse(Base):
    __tablename__ = "cyber_checklist_responses"
    __table_args__ = (
        UniqueConstraint("checklist_id", "assessment_scope", name="uq_cyber_resp_chk_scope"),
        CheckConstraint("response_status IN ('NOT_ASSESSED','COMPLIANT','PARTIAL','NON_COMPLIANT','NA')", name="ck_cyber_resp_status"),
        CheckConstraint("effectiveness IN ('NOT_EVALUATED','EFFECTIVE','PARTIALLY_EFFECTIVE','INEFFECTIVE')", name="ck_cyber_resp_eff"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    checklist_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("cyber_checklists.id", ondelete="CASCADE"), nullable=False, index=True)
    assessment_scope: Mapped[str] = mapped_column(String(80), nullable=False, default="BANK_WIDE")
    response_status: Mapped[str] = mapped_column(String(20), nullable=False, default="NOT_ASSESSED")
    effectiveness: Mapped[str] = mapped_column(String(24), nullable=False, default="NOT_EVALUATED")
    evidence_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    risk_accepted_by_email: Mapped[str | None] = mapped_column(String(320), nullable=True)
    assessed_by_email: Mapped[str] = mapped_column(String(320), nullable=False)
    updated_at_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)
