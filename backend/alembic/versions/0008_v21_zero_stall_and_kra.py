"""v2.1 Zero-Stall & Consequence Governance tables (KNF, BLK, KRA)."""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0008_v21_zero_stall_and_kra"
down_revision = "0007_fk_and_log_indexes"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "kickoff_nominations",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("display_id", sa.String(18), nullable=False, unique=True),
        sa.Column("audit_id", sa.BigInteger(), sa.ForeignKey("audits.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("dept_head_email", sa.String(320), nullable=False),
        sa.Column("primary_spoc_email", sa.String(320), nullable=True),
        sa.Column("co_spoc_email", sa.String(320), nullable=True),
        sa.Column("risk_owner_email", sa.String(320), nullable=True),
        sa.Column("control_owner_email", sa.String(320), nullable=True),
        sa.Column("status", sa.String(40), nullable=False, server_default="PENDING_NOMINATION"),
        sa.Column("sent_at_utc", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("sla_due_utc", sa.DateTime(timezone=True), nullable=False),
        sa.Column("responded_at_utc", sa.DateTime(timezone=True), nullable=True),
        sa.Column("wrong_tag_flagged_at_utc", sa.DateTime(timezone=True), nullable=True),
        sa.Column("wrong_tag_reason", sa.Text(), nullable=True),
        sa.Column("deemed_fallback_applied", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("created_by_email", sa.String(320), nullable=False),
        sa.Column("created_at_utc", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
    )
    op.create_index("ix_knf_audit_id", "kickoff_nominations", ["audit_id"])
    op.create_index("ix_knf_status_sla", "kickoff_nominations", ["status", "sla_due_utc"])

    op.create_table(
        "blocker_shifts",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("display_id", sa.String(18), nullable=False, unique=True),
        sa.Column("target_module", sa.String(8), nullable=False),
        sa.Column("target_record_id", sa.String(18), nullable=False),
        sa.Column("raised_by_email", sa.String(320), nullable=False),
        sa.Column("blocking_dept_head_email", sa.String(320), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("status", sa.String(32), nullable=False, server_default="PENDING_VERIFICATION"),
        sa.Column("sla_clock_paused", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("verified_by_email", sa.String(320), nullable=True),
        sa.Column("verified_at_utc", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at_utc", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.CheckConstraint("target_module IN ('IND', 'OBS', 'ACT')", name="ck_blk_target_module"),
    )
    op.create_index("ix_blk_target", "blocker_shifts", ["target_module", "target_record_id"])
    op.create_index("ix_blk_status", "blocker_shifts", ["status"])

    op.create_table(
        "kra_scorecards",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("display_id", sa.String(18), nullable=False, unique=True),
        sa.Column("financial_year", sa.String(12), nullable=False),
        sa.Column("quarter", sa.String(4), nullable=False),
        sa.Column("owner_email", sa.String(320), nullable=False),
        sa.Column("role_bucket", sa.String(32), nullable=False),
        sa.Column("base_score", sa.Numeric(6, 2), nullable=False, server_default="100.00"),
        sa.Column("tat_delay_deduction", sa.Numeric(6, 2), nullable=False, server_default="0.00"),
        sa.Column("design_gap_deduction", sa.Numeric(6, 2), nullable=False, server_default="0.00"),
        sa.Column("operating_gap_deduction", sa.Numeric(6, 2), nullable=False, server_default="0.00"),
        sa.Column("data_quality_deduction", sa.Numeric(6, 2), nullable=False, server_default="0.00"),
        sa.Column("cosmetic_closure_deduction", sa.Numeric(6, 2), nullable=False, server_default="0.00"),
        sa.Column("blocker_shield_count", sa.BigInteger(), nullable=False, server_default="0"),
        sa.Column("final_score", sa.Numeric(6, 2), nullable=False, server_default="100.00"),
        sa.Column("consequence_band", sa.String(32), nullable=False, server_default="GREEN_ON_TRACK"),
        sa.Column("appraisal_cap", sa.String(40), nullable=True),
        sa.Column("bonus_deduction_pct", sa.Numeric(5, 2), nullable=False, server_default="0.00"),
        sa.Column("created_at_utc", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.CheckConstraint("final_score >= 0 AND final_score <= 100", name="ck_kra_score_range"),
    )
    op.create_index("ix_kra_fy_q_owner", "kra_scorecards", ["financial_year", "quarter", "owner_email"])


def downgrade() -> None:
    op.drop_table("kra_scorecards")
    op.drop_table("blocker_shifts")
    op.drop_table("kickoff_nominations")
