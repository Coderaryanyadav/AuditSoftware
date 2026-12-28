"""Persist Excel Col X/Y (last_audited_quarter, next_scheduled_quarter) on entity_risk_assessments.

Revision ID: 0020_era_quarter_rollforward
Revises: 0019_blueprint_v21_full_parity
Create Date: 2026-12-28
"""
from __future__ import annotations

from alembic import op

revision = "0020_era_quarter_rollforward"
down_revision = "0019_blueprint_v21_full_parity"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE entity_risk_assessments ADD COLUMN IF NOT EXISTS last_audited_quarter VARCHAR(2)")
    op.execute("ALTER TABLE entity_risk_assessments ADD COLUMN IF NOT EXISTS next_scheduled_quarter VARCHAR(40)")
    op.execute(
        "ALTER TABLE entity_risk_assessments DROP CONSTRAINT IF EXISTS ck_era_last_qtr"
    )
    op.execute(
        "ALTER TABLE entity_risk_assessments ADD CONSTRAINT ck_era_last_qtr "
        "CHECK (last_audited_quarter IS NULL OR last_audited_quarter IN ('Q1','Q2','Q3','Q4'))"
    )


def downgrade() -> None:
    op.execute("ALTER TABLE entity_risk_assessments DROP CONSTRAINT IF EXISTS ck_era_last_qtr")
    op.execute("ALTER TABLE entity_risk_assessments DROP COLUMN IF EXISTS next_scheduled_quarter")
    op.execute("ALTER TABLE entity_risk_assessments DROP COLUMN IF EXISTS last_audited_quarter")
