"""Phase 3 (CRCIC Universes, Standards Crosswalk, Ingestion), Phase 4 (Fieldwork), Phase 5 (RCA)."""
from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    CHAR,
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.core.time_utils import utc_now


class MasterCause(Base):
    __tablename__ = "master_causes"
    __table_args__ = (
        CheckConstraint("display_id ~ '^CAU-[0-9]{4}-[0-9]{9}$'", name="ck_cau_did"),
        CheckConstraint(
            "category IN ('SYSTEM_IT','PROCESS','PEOPLE','BC_VENDOR','GOVERNANCE')",
            name="ck_cau_cat",
        ),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    display_id: Mapped[str] = mapped_column(CHAR(18), nullable=False, unique=True, index=True)
    title: Mapped[str] = mapped_column(String(240), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    category: Mapped[str] = mapped_column(String(24), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="ACTIVE")
    created_at_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)


class MasterRisk(Base):
    __tablename__ = "master_risks"
    __table_args__ = (
        CheckConstraint("display_id ~ '^RSK-[0-9]{4}-[0-9]{9}$'", name="ck_rsk_did"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    display_id: Mapped[str] = mapped_column(CHAR(18), nullable=False, unique=True, index=True)
    cause_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("master_causes.id"), nullable=True)
    risk_event: Mapped[str] = mapped_column(String(240), nullable=False)
    potential_consequence: Mapped[str] = mapped_column(Text, nullable=False)
    risk_statement: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="ACTIVE")
    created_at_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)


class MasterControl(Base):
    __tablename__ = "master_controls"
    __table_args__ = (
        CheckConstraint("display_id ~ '^CTR-[0-9]{4}-[0-9]{9}$'", name="ck_ctr_did"),
        CheckConstraint("control_type IN ('PREVENTIVE','DETECTIVE','CORRECTIVE')", name="ck_ctr_type"),
        CheckConstraint("automation_level IN ('AUTOMATED','SEMI_AUTOMATED','MANUAL')", name="ck_ctr_auto"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    display_id: Mapped[str] = mapped_column(CHAR(18), nullable=False, unique=True, index=True)
    risk_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("master_risks.id"), nullable=True)
    cause_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("master_causes.id"), nullable=True)
    control_title: Mapped[str] = mapped_column(String(240), nullable=False)
    control_description: Mapped[str] = mapped_column(Text, nullable=False)
    control_type: Mapped[str] = mapped_column(String(20), nullable=False, default="PREVENTIVE")
    automation_level: Mapped[str] = mapped_column(String(20), nullable=False, default="MANUAL")
    default_control_owner_email: Mapped[str | None] = mapped_column(String(320), nullable=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="ACTIVE")
    created_at_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)


class MasterIndentTemplate(Base):
    __tablename__ = "master_indent_templates"
    __table_args__ = (
        CheckConstraint("display_id ~ '^IND-[0-9]{4}-[0-9]{9}$'", name="ck_ind_tpl_did"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    display_id: Mapped[str] = mapped_column(CHAR(18), nullable=False, unique=True, index=True)
    control_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("master_controls.id"), nullable=True)
    title: Mapped[str] = mapped_column(String(240), nullable=False)
    request_description: Mapped[str] = mapped_column(Text, nullable=False)
    created_at_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)


class MasterChecklistTemplate(Base):
    __tablename__ = "master_checklist_templates"
    __table_args__ = (
        CheckConstraint("display_id ~ '^CHK-[0-9]{4}-[0-9]{9}$'", name="ck_chk_tpl_did"),
        CheckConstraint("test_type IN ('TOD','TOE','SUBSTANTIVE')", name="ck_chk_tpl_type"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    display_id: Mapped[str] = mapped_column(CHAR(18), nullable=False, unique=True, index=True)
    control_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("master_controls.id"), nullable=True)
    step_title: Mapped[str] = mapped_column(String(240), nullable=False)
    test_procedure: Mapped[str] = mapped_column(Text, nullable=False)
    test_type: Mapped[str] = mapped_column(String(16), nullable=False, default="TOE")
    created_at_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)


class StandardClause(Base):
    __tablename__ = "standards_library"
    __table_args__ = (
        CheckConstraint("display_id ~ '^STD-[0-9]{4}-[0-9]{9}$'", name="ck_std_did"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    display_id: Mapped[str] = mapped_column(CHAR(18), nullable=False, unique=True, index=True)
    framework_name: Mapped[str] = mapped_column(String(160), nullable=False, index=True)
    version: Mapped[str] = mapped_column(String(40), nullable=False, default="2026")
    clause_number: Mapped[str] = mapped_column(String(60), nullable=False)
    clause_title: Mapped[str] = mapped_column(String(240), nullable=False)
    requirement_text: Mapped[str] = mapped_column(Text, nullable=False)
    is_applicable: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)


class ControlStandardMapping(Base):
    __tablename__ = "control_standard_mapping"
    __table_args__ = (
        CheckConstraint("display_id ~ '^CSM-[0-9]{4}-[0-9]{9}$'", name="ck_csm_did"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    display_id: Mapped[str] = mapped_column(CHAR(18), nullable=False, unique=True, index=True)
    control_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("master_controls.id", ondelete="CASCADE"), nullable=False)
    standard_clause_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("standards_library.id", ondelete="CASCADE"), nullable=False)
    created_at_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)


class RegulatoryIngestion(Base):
    __tablename__ = "regulatory_ingestions"
    __table_args__ = (
        CheckConstraint("display_id ~ '^ING-[0-9]{4}-[0-9]{9}$'", name="ck_ing_did"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    display_id: Mapped[str] = mapped_column(CHAR(18), nullable=False, unique=True, index=True)
    framework_name: Mapped[str] = mapped_column(String(160), nullable=False)
    source_filename: Mapped[str] = mapped_column(String(240), nullable=False)
    source_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="AI_DRAFT")
    uploaded_by_email: Mapped[str] = mapped_column(String(320), nullable=False)
    created_at_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)


class IngestionStagingItem(Base):
    __tablename__ = "ingestion_staging_items"
    __table_args__ = (
        CheckConstraint(
            "status IN ('AI_DRAFT','REVIEWED','APPROVED','MARKED_NA','MERGED_EXISTING')",
            name="ck_ing_item_status",
        ),
        CheckConstraint(
            "similarity_score IS NULL OR (similarity_score >= 0 AND similarity_score <= 1)",
            name="ck_ing_sim_score_range",
        ),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    ingestion_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("regulatory_ingestions.id", ondelete="CASCADE"), nullable=False)
    clause_number: Mapped[str] = mapped_column(String(60), nullable=False)
    requirement_text: Mapped[str] = mapped_column(Text, nullable=False)
    draft_crcic_json: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    duplicate_control_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("master_controls.id"), nullable=True)
    similarity_score: Mapped[Decimal | None] = mapped_column(Numeric(5, 4), nullable=True)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="AI_DRAFT")
    committed_ids_json: Mapped[dict | None] = mapped_column(JSONB, nullable=True)


class AuditIndent(Base):
    __tablename__ = "audit_indents"
    __table_args__ = (
        CheckConstraint("display_id ~ '^IND-[0-9]{4}-[0-9]{9}$'", name="ck_aud_ind_did"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    display_id: Mapped[str] = mapped_column(CHAR(18), nullable=False, unique=True, index=True)
    audit_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("audits.id", ondelete="CASCADE"), nullable=False)
    scope_risk_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("audit_scope_risks.id"), nullable=True)
    title: Mapped[str] = mapped_column(String(240), nullable=False)
    request_description: Mapped[str] = mapped_column(Text, nullable=False)
    spoc_email: Mapped[str] = mapped_column(String(320), nullable=False)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="OPEN")
    evidence_file_name: Mapped[str | None] = mapped_column(String(240), nullable=True)
    evidence_sha256: Mapped[str | None] = mapped_column(String(64), nullable=True)
    uploaded_by_email: Mapped[str | None] = mapped_column(String(320), nullable=True)
    uploaded_at_utc: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)


class AuditChecklist(Base):
    __tablename__ = "audit_checklists"
    __table_args__ = (
        CheckConstraint("display_id ~ '^CHK-[0-9]{4}-[0-9]{9}$'", name="ck_aud_chk_did"),
        CheckConstraint("test_type IN ('TOD','TOE','SUBSTANTIVE')", name="ck_aud_chk_type"),
        CheckConstraint("result IN ('PENDING','PASS','FAIL','NA')", name="ck_aud_chk_result"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    display_id: Mapped[str] = mapped_column(CHAR(18), nullable=False, unique=True, index=True)
    audit_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("audits.id", ondelete="CASCADE"), nullable=False)
    scope_risk_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("audit_scope_risks.id"), nullable=True)
    indent_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("audit_indents.id"), nullable=True)
    step_title: Mapped[str] = mapped_column(String(240), nullable=False)
    test_type: Mapped[str] = mapped_column(String(16), nullable=False, default="TOE")
    population_size: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    sample_size: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    exceptions_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    result: Mapped[str] = mapped_column(String(12), nullable=False, default="PENDING")
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)


class ObservationRca(Base):
    __tablename__ = "observation_rcas"
    __table_args__ = (
        CheckConstraint("display_id ~ '^RCA-[0-9]{4}-[0-9]{9}$'", name="ck_rca_did"),
        CheckConstraint(
            "category IN ('SYSTEM_IT','PROCESS','PEOPLE','BC_VENDOR','GOVERNANCE')",
            name="ck_rca_cat",
        ),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    display_id: Mapped[str] = mapped_column(CHAR(18), nullable=False, unique=True, index=True)
    observation_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("observations.id", ondelete="CASCADE"), nullable=False)
    category: Mapped[str] = mapped_column(String(24), nullable=False)
    why_summary: Mapped[str] = mapped_column(Text, nullable=False)
    promoted_cause_display_id: Mapped[str | None] = mapped_column(CHAR(18), nullable=True)
    created_at_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)
