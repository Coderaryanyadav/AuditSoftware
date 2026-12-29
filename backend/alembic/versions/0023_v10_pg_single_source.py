"""Move v10 methodology config & schedule overrides to PostgreSQL single source of truth.

Revision ID: 0023_v10_pg_single_source
Revises: 0022_drop_cyber_tables
Create Date: 2026-12-29
"""

from alembic import op

revision = "0023_v10_pg_single_source"
down_revision = "0022_drop_cyber_tables"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS v10_methodology_configs (
            id BIGSERIAL PRIMARY KEY,
            config_key VARCHAR(40) NOT NULL UNIQUE,
            config_json JSONB NOT NULL DEFAULT '{}'::jsonb,
            updated_by_email VARCHAR(320),
            updated_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW()
        );
        """
    )
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS audit_schedule_overrides (
            id BIGSERIAL PRIMARY KEY,
            entity_id BIGINT NOT NULL REFERENCES audit_entities(id) ON DELETE CASCADE,
            financial_year VARCHAR(10) NOT NULL,
            status VARCHAR(24) NOT NULL,
            updated_by_email VARCHAR(320),
            updated_at_utc TIMESTAMPTZ NOT NULL DEFAULT NOW(),
            CONSTRAINT uq_schedule_override_ent_fy UNIQUE (entity_id, financial_year),
            CONSTRAINT ck_schedule_override_status CHECK (status IN ('Planned','In Progress','Completed','Deferred'))
        );
        """
    )
    op.execute(
        """
        CREATE INDEX IF NOT EXISTS ix_schedule_override_entity_id
        ON audit_schedule_overrides (entity_id);
        """
    )
    # One-time idempotent backfill from legacy JSONB custom_data['v10_status_by_fy']
    op.execute(
        """
        INSERT INTO audit_schedule_overrides (entity_id, financial_year, status, updated_by_email)
        SELECT
            e.id,
            kv.key,
            kv.value,
            'migration-0023'
        FROM audit_entities e,
             jsonb_each_text(COALESCE(e.custom_data -> 'v10_status_by_fy', '{}'::jsonb)) AS kv(key, value)
        WHERE kv.value IN ('Planned', 'In Progress', 'Completed', 'Deferred')
        ON CONFLICT (entity_id, financial_year) DO NOTHING;
        """
    )


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS audit_schedule_overrides CASCADE;")
    op.execute("DROP TABLE IF EXISTS v10_methodology_configs CASCADE;")
