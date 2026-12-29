"""Add nullable disable_date and disable_reason to audit_entities for sunset lifecycle.

Revision ID: 0024_entity_disable_date
Revises: 0023_v10_pg_single_source
Create Date: 2026-12-29
"""

from alembic import op

revision = "0024_entity_disable_date"
down_revision = "0023_v10_pg_single_source"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        ALTER TABLE audit_entities
        ADD COLUMN IF NOT EXISTS disable_date DATE NULL,
        ADD COLUMN IF NOT EXISTS disable_reason TEXT NULL;
        """
    )


def downgrade() -> None:
    op.execute(
        """
        ALTER TABLE audit_entities
        DROP COLUMN IF EXISTS disable_reason,
        DROP COLUMN IF EXISTS disable_date;
        """
    )
