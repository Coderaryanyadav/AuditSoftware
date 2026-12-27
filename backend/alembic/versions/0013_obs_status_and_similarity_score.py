"""Reconcile ck_obs_status and convert similarity_score to NUMERIC(5,4) (P1-06, P2-04)."""
from __future__ import annotations

from alembic import op

revision = "0013_obs_status_and_sim_score"
down_revision = "0012_v21_status_and_kra_unique"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        DO $$
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'ck_obs_status') THEN
                ALTER TABLE observations ADD CONSTRAINT ck_obs_status
                CHECK (status IN ('OPEN','IN_PROGRESS','IN_REMEDIATION','PENDING_VERIFICATION','VERIFIED_CLOSED')) NOT VALID;
            END IF;
        END $$;
        """
    )
    op.execute(
        """
        DO $$
        BEGIN
            IF EXISTS (
                SELECT 1 FROM information_schema.columns
                WHERE table_name = 'ingestion_staging_items'
                  AND column_name = 'similarity_score'
                  AND data_type = 'character varying'
            ) THEN
                ALTER TABLE ingestion_staging_items
                ALTER COLUMN similarity_score TYPE NUMERIC(5,4)
                USING CASE
                    WHEN similarity_score IS NULL OR btrim(similarity_score) = '' THEN NULL
                    WHEN btrim(similarity_score) ~ '^[0-9]+(\\.[0-9]+)?$' THEN LEAST(1.0000, GREATEST(0.0000, btrim(similarity_score)::NUMERIC(5,4)))
                    ELSE NULL
                END;
            END IF;
            IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'ck_ing_sim_score_range') THEN
                ALTER TABLE ingestion_staging_items ADD CONSTRAINT ck_ing_sim_score_range
                CHECK (similarity_score IS NULL OR (similarity_score >= 0 AND similarity_score <= 1)) NOT VALID;
            END IF;
        END $$;
        """
    )


def downgrade() -> None:
    op.execute("ALTER TABLE ingestion_staging_items DROP CONSTRAINT IF EXISTS ck_ing_sim_score_range;")
    op.execute("ALTER TABLE ingestion_staging_items ALTER COLUMN similarity_score TYPE VARCHAR(10) USING similarity_score::TEXT;")
    op.execute("ALTER TABLE observations DROP CONSTRAINT IF EXISTS ck_obs_status;")