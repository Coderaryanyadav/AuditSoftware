"""Blueprint v2.1 full parity: hash-chain logs, retire entities, fallback/rejection tracking, KRA locks, co-SPOCs, MIS parameter scores, report_exports, and DB triggers.

Revision ID: 0019_blueprint_v21_full_parity
Revises: 0018_ai_chat_threads_feedback
Create Date: 2026-12-28
"""
from __future__ import annotations

import sqlalchemy as sa

from alembic import op

revision = "0019_blueprint_v21_full_parity"
down_revision = "0018_ai_chat_threads_feedback"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # 1. Ch 5.2 — SHA-256 hash chaining columns on immutable audit_logs
    op.execute("ALTER TABLE audit_logs ADD COLUMN IF NOT EXISTS prev_row_hash VARCHAR(64)")
    op.execute("ALTER TABLE audit_logs ADD COLUMN IF NOT EXISTS row_hash_sha256 VARCHAR(64)")

    # 2. Ch 7 — Soft-retire columns on audit_entities
    op.execute("ALTER TABLE audit_entities ADD COLUMN IF NOT EXISTS is_retired BOOLEAN NOT NULL DEFAULT FALSE")
    op.execute("ALTER TABLE audit_entities ADD COLUMN IF NOT EXISTS retired_at_utc TIMESTAMPTZ")
    op.execute("ALTER TABLE audit_entities ADD COLUMN IF NOT EXISTS retired_reason TEXT")

    # 3. Ch 33 — Deemed fallback ACT-001 + cosmetic closure gap tracking on action_plans
    op.execute("ALTER TABLE action_plans ADD COLUMN IF NOT EXISTS is_deemed_fallback_act BOOLEAN NOT NULL DEFAULT FALSE")
    op.execute("ALTER TABLE action_plans ADD COLUMN IF NOT EXISTS closure_rejection_count SMALLINT NOT NULL DEFAULT 0")
    op.execute("ALTER TABLE action_plans ADD COLUMN IF NOT EXISTS last_closure_rejection_reason VARCHAR(40)")

    # 4. Ch 28 — SPOC safe-harbor & evidence rejection tracking on audit_indents
    op.execute("ALTER TABLE audit_indents ADD COLUMN IF NOT EXISTS indent_rejection_count SMALLINT NOT NULL DEFAULT 0")
    op.execute("ALTER TABLE audit_indents ADD COLUMN IF NOT EXISTS last_indent_rejection_reason VARCHAR(40)")

    # 5. Ch 34.2 — HR lock & malus flags on kra_scorecards
    op.execute("ALTER TABLE kra_scorecards ADD COLUMN IF NOT EXISTS hold_malus_flag BOOLEAN NOT NULL DEFAULT FALSE")
    op.execute("ALTER TABLE kra_scorecards ADD COLUMN IF NOT EXISTS is_locked_for_hr BOOLEAN NOT NULL DEFAULT FALSE")
    op.execute("ALTER TABLE kra_scorecards ADD COLUMN IF NOT EXISTS locked_by_email VARCHAR(320)")
    op.execute("ALTER TABLE kra_scorecards ADD COLUMN IF NOT EXISTS locked_at_utc TIMESTAMPTZ")

    # 6. Ch 26.3 — Technical / External Co-SPOCs table
    op.create_table(
        "audit_co_spocs",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("audit_id", sa.BigInteger(), sa.ForeignKey("audits.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("email", sa.String(320), nullable=False),
        sa.Column("role_label", sa.String(80), nullable=False, server_default="CO_SPOC"),
        sa.Column("added_by_email", sa.String(320), nullable=False),
        sa.Column("created_at_utc", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("audit_id", "email", name="uq_audit_co_spocs_audit_email"),
    )

    # 7. Ch 13 — Raw MIS parameter evidence table for ERAs
    op.create_table(
        "entity_parameter_scores",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("era_id", sa.BigInteger(), sa.ForeignKey("entity_risk_assessments.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("parameter_number", sa.Integer(), nullable=False),
        sa.Column("raw_metric_value", sa.String(200), nullable=False),
        sa.Column("evidence_ref", sa.String(500), nullable=True),
        sa.Column("verified_by_email", sa.String(320), nullable=True),
        sa.Column("created_at_utc", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("era_id", "parameter_number", name="uq_eps_era_param"),
    )

    # 8. Ch 35 — Dedicated report_exports audit registry
    op.create_table(
        "report_exports",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("audit_id", sa.BigInteger(), sa.ForeignKey("audits.id", ondelete="SET NULL"), nullable=True, index=True),
        sa.Column("export_scope", sa.String(40), nullable=False, server_default="AUDIT_REPORT"),
        sa.Column("export_format", sa.String(16), nullable=False),
        sa.Column("filename", sa.String(255), nullable=False),
        sa.Column("sha256", sa.String(64), nullable=False),
        sa.Column("exported_by_email", sa.String(320), nullable=False),
        sa.Column("exported_at_utc", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    # 9. Ch 33.2 — PostgreSQL trigger guarding 100% child ACT closure roll-up on observations
    op.execute(
        """
        CREATE OR REPLACE FUNCTION guard_observation_closure()
        RETURNS TRIGGER LANGUAGE plpgsql AS $$
        DECLARE
            v_open_acts INT;
        BEGIN
            IF NEW.status = 'VERIFIED_CLOSED' AND OLD.status <> 'VERIFIED_CLOSED' THEN
                SELECT COUNT(*) INTO v_open_acts
                FROM action_plans
                WHERE observation_id = NEW.id AND status <> 'VERIFIED_CLOSED';
                IF v_open_acts > 0 THEN
                    RAISE EXCEPTION 'OBS_CLOSURE_LOCK: % cannot close while % child ACT(s) remain open.', NEW.display_id, v_open_acts;
                END IF;
            END IF;
            RETURN NEW;
        END;
        $$;
        """
    )
    op.execute("DROP TRIGGER IF EXISTS trg_guard_obs_closure ON observations")
    op.execute(
        """
        CREATE TRIGGER trg_guard_obs_closure
        BEFORE UPDATE OF status ON observations
        FOR EACH ROW EXECUTE FUNCTION guard_observation_closure();
        """
    )


def downgrade() -> None:
    op.execute("DROP TRIGGER IF EXISTS trg_guard_obs_closure ON observations")
    op.execute("DROP FUNCTION IF EXISTS guard_observation_closure()")
    op.drop_table("report_exports")
    op.drop_table("entity_parameter_scores")
    op.drop_table("audit_co_spocs")
    op.execute("ALTER TABLE kra_scorecards DROP COLUMN IF EXISTS locked_at_utc")
    op.execute("ALTER TABLE kra_scorecards DROP COLUMN IF EXISTS locked_by_email")
    op.execute("ALTER TABLE kra_scorecards DROP COLUMN IF EXISTS is_locked_for_hr")
    op.execute("ALTER TABLE kra_scorecards DROP COLUMN IF EXISTS hold_malus_flag")
    op.execute("ALTER TABLE audit_indents DROP COLUMN IF EXISTS last_indent_rejection_reason")
    op.execute("ALTER TABLE audit_indents DROP COLUMN IF EXISTS indent_rejection_count")
    op.execute("ALTER TABLE action_plans DROP COLUMN IF EXISTS last_closure_rejection_reason")
    op.execute("ALTER TABLE action_plans DROP COLUMN IF EXISTS closure_rejection_count")
    op.execute("ALTER TABLE action_plans DROP COLUMN IF EXISTS is_deemed_fallback_act")
    op.execute("ALTER TABLE audit_entities DROP COLUMN IF EXISTS retired_reason")
    op.execute("ALTER TABLE audit_entities DROP COLUMN IF EXISTS retired_at_utc")
    op.execute("ALTER TABLE audit_entities DROP COLUMN IF EXISTS is_retired")
    op.execute("ALTER TABLE audit_logs DROP COLUMN IF EXISTS row_hash_sha256")
    op.execute("ALTER TABLE audit_logs DROP COLUMN IF EXISTS prev_row_hash")
