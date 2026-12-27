"""Add v2.1 status CheckConstraints and KRA quarterly uniqueness (P2-08, P2-09)."""
from __future__ import annotations

from alembic import op

revision = "0012_v21_status_and_kra_unique"
down_revision = "0011_part2_schema_hardening"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        DO $$
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'ck_knf_status') THEN
                ALTER TABLE kickoff_nominations ADD CONSTRAINT ck_knf_status
                CHECK (status IN ('PENDING_NOMINATION','NOMINATED','WRONG_TAG_PENDING_REVERT','REVERTED_TO_DEPT_HEAD','DEEMED_AUTO_FALLBACK')) NOT VALID;
            END IF;
            IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'ck_blk_status') THEN
                ALTER TABLE blocker_shifts ADD CONSTRAINT ck_blk_status
                CHECK (status IN ('PENDING_VERIFICATION','VERIFIED_SHIFTED','REJECTED')) NOT VALID;
            END IF;
            IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'uq_kra_fy_q_owner') THEN
                ALTER TABLE kra_scorecards ADD CONSTRAINT uq_kra_fy_q_owner
                UNIQUE (financial_year, quarter, owner_email, role_bucket);
            END IF;
        END $$;
        """
    )


def downgrade() -> None:
    op.execute("ALTER TABLE kra_scorecards DROP CONSTRAINT IF EXISTS uq_kra_fy_q_owner;")
    op.execute("ALTER TABLE blocker_shifts DROP CONSTRAINT IF EXISTS ck_blk_status;")
    op.execute("ALTER TABLE kickoff_nominations DROP CONSTRAINT IF EXISTS ck_knf_status;")
