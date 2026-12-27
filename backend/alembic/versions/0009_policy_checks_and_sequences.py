"""Add bank_policy_config CheckConstraints, DEFAULT audit_logs partition, and 26-prefix sequence seeds."""
from __future__ import annotations

from datetime import UTC, datetime

from alembic import op

revision = "0009_policy_checks_and_sequences"
down_revision = "0008_v21_zero_stall_and_kra"
branch_labels = None
depends_on = None

ALL_PREFIXES = (
    "ENT", "MTH", "ERA", "PLN", "AUD", "CAU", "RSK", "CTR", "STD",
    "CSM", "ING", "IND", "CHK", "OBS", "ACT", "RCA", "USR", "DSH", "LOG",
    "KNF", "BLK", "KRA", "ESC", "AFI", "EXT", "RVN",
)


def upgrade() -> None:
    # 1. DB-level CheckConstraints on bank_policy_config
    op.create_check_constraint(
        "ck_bpc_cutoffs_order",
        "bank_policy_config",
        "low_max > 0 AND low_max < medium_max AND medium_max < high_max",
    )
    op.create_check_constraint(
        "ck_bpc_ceilings",
        "bank_policy_config",
        "freq_eh_vh_h_months BETWEEN 1 AND 36 "
        "AND freq_medium_months BETWEEN 1 AND 36 "
        "AND freq_low_months BETWEEN 1 AND 36 "
        "AND regulatory_ceiling_months BETWEEN 1 AND 36 "
        "AND ceiling_watch_months < ceiling_warn_months "
        "AND ceiling_warn_months <= regulatory_ceiling_months",
    )
    op.create_check_constraint(
        "ck_bpc_nonneg_deductions",
        "bank_policy_config",
        "deduct_high_obs >= 0 AND deduct_med_obs >= 0 AND deduct_low_obs >= 0 "
        "AND deduct_repeat_obs >= 0 AND deduct_chk_fail_per_pct >= 0 "
        "AND high_obs_anti_dilution_cap BETWEEN 0 AND 100",
    )
    op.create_check_constraint(
        "ck_bpc_auth_bounds",
        "bank_policy_config",
        "otp_ttl_minutes > 0 AND otp_max_attempts > 0 "
        "AND session_timeout_minutes > 0 AND magic_link_expiry_days > 0",
    )

    # 2. DEFAULT partition on audit_logs so inserts never fail between rollovers
    op.execute(
        "CREATE TABLE IF NOT EXISTS audit_logs_default PARTITION OF audit_logs DEFAULT;"
    )

    # 3. Dynamically pre-seed all 26 prefixes for current + next year (idempotent)
    current_year = datetime.now(UTC).year
    for year in (current_year, current_year + 1):
        for prefix in ALL_PREFIXES:
            op.execute(
                f"INSERT INTO id_sequences (prefix, year, last_val) "
                f"VALUES ('{prefix}', {year}, 0) "
                f"ON CONFLICT (prefix, year) DO NOTHING;"
            )


def downgrade() -> None:
    op.drop_constraint("ck_bpc_auth_bounds", "bank_policy_config", type_="check")
    op.drop_constraint("ck_bpc_nonneg_deductions", "bank_policy_config", type_="check")
    op.drop_constraint("ck_bpc_ceilings", "bank_policy_config", type_="check")
    op.drop_constraint("ck_bpc_cutoffs_order", "bank_policy_config", type_="check")
