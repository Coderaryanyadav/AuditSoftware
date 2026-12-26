"""Clean Day-1 production schema — seeds ONLY the 19 id_sequences prefixes (zero demo data).

Revision ID: 0001_clean_production_schema
Revises:
Create Date: 2026-12-27 00:00:00+00:00
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0001_clean_production_schema"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

PREFIXES = (
    "ENT", "MTH", "ERA", "PLN", "AUD", "CAU", "RSK", "CTR", "STD",
    "CSM", "ING", "IND", "CHK", "OBS", "ACT", "RCA", "USR", "DSH", "LOG",
)


def upgrade() -> None:
    op.create_table(
        "id_sequences",
        sa.Column("prefix", sa.CHAR(3), nullable=False),
        sa.Column("year", sa.Integer(), nullable=False),
        sa.Column("last_val", sa.BigInteger(), nullable=False, server_default="0"),
        sa.PrimaryKeyConstraint("prefix", "year"),
    )
    # Seed ONLY the 19 id_sequences prefixes with last_val = 0 (zero demo rows!)
    for pfx in PREFIXES:
        op.execute(f"INSERT INTO id_sequences (prefix, year, last_val) VALUES ('{pfx}', 2026, 0) ON CONFLICT DO NOTHING;")

    op.create_table(
        "domain_whitelist",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("domain", sa.String(255), nullable=False),
        sa.Column("is_external_vendor_override", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("updated_by_email", sa.String(320), nullable=True),
        sa.Column("created_at_utc", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()")),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("domain"),
    )
    op.create_table(
        "users",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("display_id", sa.CHAR(18), nullable=False),
        sa.Column("email", sa.String(320), nullable=False),
        sa.Column("full_name", sa.String(200), nullable=False),
        sa.Column("role", sa.String(40), nullable=False),
        sa.Column("department", sa.String(120), nullable=False),
        sa.Column("is_audit_function", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("audit_tenure_start_date", sa.Date(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at_utc", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()")),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("display_id"),
        sa.UniqueConstraint("email"),
    )
    op.create_table(
        "otp_challenges",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("email", sa.String(320), nullable=False),
        sa.Column("purpose", sa.String(30), nullable=False),
        sa.Column("magic_link_token_hash", sa.String(64), nullable=True),
        sa.Column("otp_hash", sa.String(64), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("max_attempts", sa.Integer(), nullable=False, server_default="3"),
        sa.Column("expires_at_utc", sa.DateTime(timezone=True), nullable=False),
        sa.Column("consumed_at_utc", sa.DateTime(timezone=True), nullable=True),
        sa.Column("request_ip", sa.String(64), nullable=True),
        sa.Column("created_at_utc", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()")),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "magic_links",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("token_hash", sa.String(64), nullable=False),
        sa.Column("auditee_email", sa.String(320), nullable=False),
        sa.Column("target_module", sa.CHAR(3), nullable=False),
        sa.Column("target_record_id", sa.CHAR(18), nullable=False),
        sa.Column("allowed_actions", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("is_revoked", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("issued_by_email", sa.String(320), nullable=False),
        sa.Column("created_at_utc", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()")),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("token_hash"),
    )
    op.create_table(
        "auth_sessions",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("token_hash", sa.String(64), nullable=False),
        sa.Column("session_tier", sa.String(20), nullable=False),
        sa.Column("user_id", sa.BigInteger(), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("actor_email", sa.String(320), nullable=False),
        sa.Column("actor_role", sa.String(40), nullable=False),
        sa.Column("is_audit_function", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("scoped_target_module", sa.CHAR(3), nullable=True),
        sa.Column("scoped_target_record_id", sa.CHAR(18), nullable=True),
        sa.Column("ip_address", sa.String(64), nullable=True),
        sa.Column("user_agent", sa.Text(), nullable=True),
        sa.Column("last_activity_utc", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()")),
        sa.Column("expires_at_utc", sa.DateTime(timezone=True), nullable=False),
        sa.Column("is_revoked", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("token_hash"),
    )
    op.execute(
        """
        CREATE TABLE audit_logs (
            id                BIGINT GENERATED ALWAYS AS IDENTITY,
            display_id        CHAR(18) NOT NULL CHECK (display_id ~ '^LOG-[0-9]{4}-[0-9]{9}$'),
            timestamp_utc     TIMESTAMPTZ NOT NULL DEFAULT NOW(),
            actor_email       VARCHAR(320) NOT NULL,
            actor_role        VARCHAR(40) NOT NULL,
            audit_id_context  CHAR(18),
            module_name       VARCHAR(40) NOT NULL,
            record_id         VARCHAR(64),
            action_type       VARCHAR(30) NOT NULL,
            old_value_json    JSONB,
            new_value_json    JSONB,
            ip_address        INET,
            user_agent        TEXT,
            PRIMARY KEY (id, timestamp_utc)
        ) PARTITION BY RANGE (timestamp_utc);
        """
    )
    op.execute(
        """
        CREATE TABLE audit_logs_2026_12 PARTITION OF audit_logs
            FOR VALUES FROM ('2026-12-01 00:00:00+00') TO ('2027-01-01 00:00:00+00');
        """
    )
    op.execute(
        """
        CREATE TABLE audit_logs_2027_01 PARTITION OF audit_logs
            FOR VALUES FROM ('2027-01-01 00:00:00+00') TO ('2027-02-01 00:00:00+00');
        """
    )
    op.execute("REVOKE UPDATE, DELETE, TRUNCATE ON audit_logs FROM PUBLIC;")
    op.execute(
        """
        CREATE OR REPLACE FUNCTION prevent_audit_log_mutation()
        RETURNS TRIGGER LANGUAGE plpgsql AS $$
        BEGIN
            RAISE EXCEPTION 'WORM_VIOLATION: audit_logs is strictly append-only; % is prohibited.', TG_OP;
        END;
        $$;
        """
    )
    op.execute(
        """
        CREATE TRIGGER trg_audit_logs_immutable
        BEFORE UPDATE OR DELETE ON audit_logs
        FOR EACH ROW EXECUTE FUNCTION prevent_audit_log_mutation();
        """
    )


def downgrade() -> None:
    op.execute("DROP TRIGGER IF EXISTS trg_audit_logs_immutable ON audit_logs;")
    op.execute("DROP FUNCTION IF EXISTS prevent_audit_log_mutation();")
    op.execute("DROP TABLE IF EXISTS audit_logs CASCADE;")
    op.drop_table("auth_sessions")
    op.drop_table("magic_links")
    op.drop_table("otp_challenges")
    op.drop_table("users")
    op.drop_table("domain_whitelist")
    op.drop_table("id_sequences")
