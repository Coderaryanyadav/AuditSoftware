"""v2.1 Zero-Stall & Consequence Governance Models: KNF, BLK, KRA."""
from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Numeric,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class KickoffNomination(Base):
    """KNF: Day-1 Department Head kickoff nomination with 72h SLA & Hour-73 auto-fallback."""

    __tablename__ = "kickoff_nominations"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    display_id: Mapped[str] = mapped_column(String(18), unique=True, nullable=False, index=True)
    audit_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("audits.id", ondelete="RESTRICT"), nullable=False, index=True)
    dept_head_email: Mapped[str] = mapped_column(String(320), nullable=False)
    primary_spoc_email: Mapped[str | None] = mapped_column(String(320), nullable=True)
    co_spoc_email: Mapped[str | None] = mapped_column(String(320), nullable=True)
    risk_owner_email: Mapped[str | None] = mapped_column(String(320), nullable=True)
    control_owner_email: Mapped[str | None] = mapped_column(String(320), nullable=True)
    status: Mapped[str] = mapped_column(String(40), nullable=False, default="PENDING_NOMINATION", index=True)
    sent_at_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    sla_due_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    responded_at_utc: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    wrong_tag_flagged_at_utc: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    wrong_tag_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    deemed_fallback_applied: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_by_email: Mapped[str] = mapped_column(String(320), nullable=False)
    created_at_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class BlockerShift(Base):
    """BLK: Universal Blocker-Shift protecting SPOC, Obs Owner & Action Owner SLA clocks."""

    __tablename__ = "blocker_shifts"
    __table_args__ = (
        CheckConstraint("target_module IN ('IND', 'OBS', 'ACT')", name="ck_blk_target_module"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    display_id: Mapped[str] = mapped_column(String(18), unique=True, nullable=False, index=True)
    target_module: Mapped[str] = mapped_column(String(8), nullable=False, index=True)
    target_record_id: Mapped[str] = mapped_column(String(18), nullable=False, index=True)
    raised_by_email: Mapped[str] = mapped_column(String(320), nullable=False)
    blocking_dept_head_email: Mapped[str] = mapped_column(String(320), nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="PENDING_VERIFICATION", index=True)
    sla_clock_paused: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    verified_by_email: Mapped[str | None] = mapped_column(String(320), nullable=True)
    verified_at_utc: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class KraScorecard(Base):
    """KRA: Quarterly pure-Decimal 0-100 HR accountability scorecard (no floats)."""

    __tablename__ = "kra_scorecards"
    __table_args__ = (
        CheckConstraint("final_score >= 0 AND final_score <= 100", name="ck_kra_score_range"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    display_id: Mapped[str] = mapped_column(String(18), unique=True, nullable=False, index=True)
    financial_year: Mapped[str] = mapped_column(String(12), nullable=False, index=True)
    quarter: Mapped[str] = mapped_column(String(4), nullable=False, index=True)
    owner_email: Mapped[str] = mapped_column(String(320), nullable=False, index=True)
    role_bucket: Mapped[str] = mapped_column(String(32), nullable=False)
    base_score: Mapped[Decimal] = mapped_column(Numeric(6, 2), nullable=False, default=Decimal("100.00"))
    tat_delay_deduction: Mapped[Decimal] = mapped_column(Numeric(6, 2), nullable=False, default=Decimal("0.00"))
    design_gap_deduction: Mapped[Decimal] = mapped_column(Numeric(6, 2), nullable=False, default=Decimal("0.00"))
    operating_gap_deduction: Mapped[Decimal] = mapped_column(Numeric(6, 2), nullable=False, default=Decimal("0.00"))
    data_quality_deduction: Mapped[Decimal] = mapped_column(Numeric(6, 2), nullable=False, default=Decimal("0.00"))
    cosmetic_closure_deduction: Mapped[Decimal] = mapped_column(Numeric(6, 2), nullable=False, default=Decimal("0.00"))
    blocker_shield_count: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)
    final_score: Mapped[Decimal] = mapped_column(Numeric(6, 2), nullable=False, default=Decimal("100.00"))
    consequence_band: Mapped[str] = mapped_column(String(32), nullable=False, default="GREEN_ON_TRACK")
    appraisal_cap: Mapped[str | None] = mapped_column(String(40), nullable=True)
    bonus_deduction_pct: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False, default=Decimal("0.00"))
    created_at_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
