"""Add WORM TRUNCATE statement trigger and UNIQUE integrity constraints."""
from __future__ import annotations

from alembic import op

revision = "0006_worm_truncate_and_uniques"
down_revision = "0005_bank_policy_config"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        DO $$
        BEGIN
            IF NOT EXISTS (
                SELECT 1 FROM pg_trigger WHERE tgname = 'trg_audit_logs_no_truncate'
            ) THEN
                CREATE TRIGGER trg_audit_logs_no_truncate
                    BEFORE TRUNCATE ON audit_logs
                    FOR EACH STATEMENT
                    EXECUTE FUNCTION prevent_audit_log_mutation();
            END IF;
        END $$;
        """
    )

    op.execute(
        """
        DO $$
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'uq_audit_logs_did_ts') THEN
                ALTER TABLE audit_logs ADD CONSTRAINT uq_audit_logs_did_ts UNIQUE (display_id, timestamp_utc);
            END IF;
            IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'uq_mth_param_number') THEN
                ALTER TABLE methodology_parameters ADD CONSTRAINT uq_mth_param_number UNIQUE (methodology_id, param_number);
            END IF;
            IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'uq_era_entity_mth_fy') THEN
                ALTER TABLE entity_risk_assessments ADD CONSTRAINT uq_era_entity_mth_fy UNIQUE (entity_id, methodology_id, financial_year);
            END IF;
            IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'uq_pln_fy_entity') THEN
                ALTER TABLE annual_audit_plans ADD CONSTRAINT uq_pln_fy_entity UNIQUE (financial_year, entity_id);
            END IF;
        END $$;
        """
    )

    op.execute(
        """
        CREATE UNIQUE INDEX IF NOT EXISTS uq_dashboard_layouts_official_tab
            ON dashboard_layouts (tab_key)
            WHERE is_official_default = true;
        """
    )


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS uq_dashboard_layouts_official_tab;")
    op.execute("ALTER TABLE annual_audit_plans DROP CONSTRAINT IF EXISTS uq_pln_fy_entity;")
    op.execute("ALTER TABLE entity_risk_assessments DROP CONSTRAINT IF EXISTS uq_era_entity_mth_fy;")
    op.execute("ALTER TABLE methodology_parameters DROP CONSTRAINT IF EXISTS uq_mth_param_number;")
    op.execute("ALTER TABLE audit_logs DROP CONSTRAINT IF EXISTS uq_audit_logs_did_ts;")
    op.execute("DROP TRIGGER IF EXISTS trg_audit_logs_no_truncate ON audit_logs;")
