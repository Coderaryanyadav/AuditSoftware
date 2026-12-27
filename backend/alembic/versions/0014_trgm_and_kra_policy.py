"""Add pg_trgm search indexes and KRA band columns in bank_policy_config (P8-08, P9-13)."""
from __future__ import annotations

from alembic import op

revision = "0014_trgm_and_kra_policy"
down_revision = "0013_obs_status_and_sim_score"
branch_labels = None
depends_on = None

_TRGM_INDEXES: tuple[tuple[str, str], ...] = (
    ("ix_trgm_ent_name", "CREATE INDEX IF NOT EXISTS ix_trgm_ent_name ON audit_entities USING gin (entity_name gin_trgm_ops)"),
    ("ix_trgm_aud_title", "CREATE INDEX IF NOT EXISTS ix_trgm_aud_title ON audits USING gin (audit_title gin_trgm_ops)"),
    ("ix_trgm_obs_title", "CREATE INDEX IF NOT EXISTS ix_trgm_obs_title ON observations USING gin (title gin_trgm_ops)"),
    ("ix_trgm_rsk_stmt", "CREATE INDEX IF NOT EXISTS ix_trgm_rsk_stmt ON master_risks USING gin (risk_statement gin_trgm_ops)"),
    ("ix_trgm_ctr_title", "CREATE INDEX IF NOT EXISTS ix_trgm_ctr_title ON master_controls USING gin (control_title gin_trgm_ops)"),
    ("ix_trgm_std_title", "CREATE INDEX IF NOT EXISTS ix_trgm_std_title ON standards_library USING gin (clause_title gin_trgm_ops)"),
)


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm;")
    for _, ddl in _TRGM_INDEXES:
        op.execute(ddl)

    op.execute(
        """
        DO $$
        BEGIN
            IF NOT EXISTS (
                SELECT 1 FROM information_schema.columns
                WHERE table_name = 'bank_policy_config' AND column_name = 'kra_green_min'
            ) THEN
                ALTER TABLE bank_policy_config
                    ADD COLUMN kra_green_min NUMERIC(5,2) NOT NULL DEFAULT 90.00,
                    ADD COLUMN kra_amber_min NUMERIC(5,2) NOT NULL DEFAULT 75.00,
                    ADD COLUMN kra_orange_min NUMERIC(5,2) NOT NULL DEFAULT 60.00;
                ALTER TABLE bank_policy_config
                    ADD CONSTRAINT ck_bpc_kra_bands_order
                    CHECK (kra_orange_min >= 0 AND kra_orange_min < kra_amber_min AND kra_amber_min < kra_green_min AND kra_green_min <= 100);
            END IF;
        END $$;
        """
    )
    # Reconcile ck_ing_item_status with models/modules.py IngestionStagingItem
    op.execute("ALTER TABLE ingestion_staging_items DROP CONSTRAINT IF EXISTS ck_ing_item_status;")
    op.execute(
        """
        ALTER TABLE ingestion_staging_items ADD CONSTRAINT ck_ing_item_status
        CHECK (status IN ('AI_DRAFT','REVIEWED','APPROVED','MARKED_NA','MERGED_EXISTING','PENDING','REJECTED','POTENTIAL_DUPLICATE')) NOT VALID;
        """
    )


def downgrade() -> None:
    op.execute("ALTER TABLE bank_policy_config DROP CONSTRAINT IF EXISTS ck_bpc_kra_bands_order;")
    op.execute(
        """
        ALTER TABLE bank_policy_config
            DROP COLUMN IF EXISTS kra_orange_min,
            DROP COLUMN IF EXISTS kra_amber_min,
            DROP COLUMN IF EXISTS kra_green_min;
        """
    )
    for idx_name, _ in reversed(_TRGM_INDEXES):
        op.execute(f"DROP INDEX IF EXISTS {idx_name};")