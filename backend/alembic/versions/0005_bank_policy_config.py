"""Add versioned bank_policy_config table to eliminate hardcoded policy numbers."""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "0005_bank_policy_config"
down_revision = "0004_competitive_upgrades"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "bank_policy_config",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("policy_configured", sa.Boolean(), nullable=False, server_default="false"),
        # Bank identity
        sa.Column("bank_name", sa.Text(), nullable=False, server_default="Small Finance Bank"),
        sa.Column("primary_domain", sa.Text(), nullable=False, server_default="yourbank.com"),
        sa.Column("financial_year_start_month", sa.Integer(), nullable=False, server_default="4"),
        sa.Column("currency_symbol", sa.Text(), nullable=False, server_default="₹"),
        # Macro scoring cutoffs (Decimal/NUMERIC)
        sa.Column("low_max", sa.Numeric(4, 2), nullable=False, server_default="1.66"),
        sa.Column("medium_max", sa.Numeric(4, 2), nullable=False, server_default="2.33"),
        sa.Column("high_max", sa.Numeric(4, 2), nullable=False, server_default="3.00"),
        # Board audit frequency policy (months)
        sa.Column("freq_eh_vh_h_months", sa.Integer(), nullable=False, server_default="12"),
        sa.Column("freq_medium_months", sa.Integer(), nullable=False, server_default="24"),
        sa.Column("freq_low_months", sa.Integer(), nullable=False, server_default="36"),
        sa.Column("regulatory_ceiling_months", sa.Integer(), nullable=False, server_default="36"),
        sa.Column("ceiling_watch_months", sa.Integer(), nullable=False, server_default="30"),
        sa.Column("ceiling_warn_months", sa.Integer(), nullable=False, server_default="33"),
        # 5-parameter magnitude thresholds
        sa.Column("fin_low_max_inr", sa.Numeric(16, 2), nullable=False, server_default="1000000.00"),
        sa.Column("fin_med_max_inr", sa.Numeric(16, 2), nullable=False, server_default="10000000.00"),
        sa.Column("rbi_fmr_threshold_inr", sa.Numeric(16, 2), nullable=False, server_default="100000.00"),
        sa.Column("customer_high_threshold", sa.Integer(), nullable=False, server_default="100"),
        # P1-S4 sample size % lookup
        sa.Column(
            "sample_size_map",
            JSONB(),
            nullable=False,
            server_default='{"P1": 100, "P2": 60, "P3": 100, "P4": 100, "P5": 30, "S1": 15, "S2": 10, "S3": 5, "S4": 5}',
        ),
        # 100-point rating engine (Decimal/NUMERIC)
        sa.Column("deduct_high_obs", sa.Numeric(5, 2), nullable=False, server_default="15.00"),
        sa.Column("deduct_med_obs", sa.Numeric(5, 2), nullable=False, server_default="5.00"),
        sa.Column("deduct_low_obs", sa.Numeric(5, 2), nullable=False, server_default="1.00"),
        sa.Column("deduct_repeat_obs", sa.Numeric(5, 2), nullable=False, server_default="5.00"),
        sa.Column("deduct_chk_fail_per_pct", sa.Numeric(5, 2), nullable=False, server_default="0.50"),
        sa.Column("high_obs_anti_dilution_cap", sa.Numeric(5, 2), nullable=False, server_default="69.99"),
        # Governance & security policies
        sa.Column("extension_abuse_threshold", sa.Integer(), nullable=False, server_default="2"),
        sa.Column("staff_tenure_min_years", sa.Integer(), nullable=False, server_default="3"),
        sa.Column("overdue_buckets_days", JSONB(), nullable=False, server_default="[30, 60]"),
        sa.Column("otp_ttl_minutes", sa.Integer(), nullable=False, server_default="5"),
        sa.Column("otp_max_attempts", sa.Integer(), nullable=False, server_default="3"),
        sa.Column("session_timeout_minutes", sa.Integer(), nullable=False, server_default="30"),
        sa.Column("magic_link_expiry_days", sa.Integer(), nullable=False, server_default="7"),
        sa.Column("acb_resolution_note", sa.Text(), nullable=True),
        sa.Column("updated_by_email", sa.Text(), nullable=True),
        sa.Column("updated_at_utc", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )


def downgrade() -> None:
    op.drop_table("bank_policy_config")
