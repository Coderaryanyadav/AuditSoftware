"""Add cause_id FK on master_controls so controls map directly to causes (backfilled from master_risks)."""
from __future__ import annotations

from alembic import op

revision = "0016_master_control_cause_fk"
down_revision = "0015_cyber_chapter_v_intel"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        DO $$
        BEGIN
            IF NOT EXISTS (
                SELECT 1 FROM information_schema.columns
                WHERE table_name = 'master_controls' AND column_name = 'cause_id'
            ) THEN
                ALTER TABLE master_controls
                    ADD COLUMN cause_id BIGINT NULL REFERENCES master_causes(id);
                CREATE INDEX IF NOT EXISTS ix_master_controls_cause_id ON master_controls (cause_id);
            END IF;
        END $$;
        """
    )
    # Backfill cause_id on existing controls from their linked risk's cause_id
    op.execute(
        """
        UPDATE master_controls mc
        SET cause_id = mr.cause_id
        FROM master_risks mr
        WHERE mc.risk_id = mr.id
          AND mc.cause_id IS NULL
          AND mr.cause_id IS NOT NULL;
        """
    )


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS ix_master_controls_cause_id;")
    op.execute("ALTER TABLE master_controls DROP COLUMN IF EXISTS cause_id;")
