"""Part 2 schema hardening: uniques, module/v2.1 CheckConstraints, and OTP rate-limit indexes."""
from __future__ import annotations

from alembic import op

revision = "0011_part2_schema_hardening"
down_revision = "0010_orm_check_constraints"
branch_labels = None
depends_on = None

CHECKS = (
    # P2-02: Missing 0003 CheckConstraints
    ("master_controls", "ck_ctr_type", "control_type IN ('PREVENTIVE','DETECTIVE','CORRECTIVE')"),
    ("master_controls", "ck_ctr_auto", "automation_level IN ('AUTOMATED','SEMI_AUTOMATED','MANUAL')"),
    ("master_checklist_templates", "ck_chk_tpl_type", "test_type IN ('TOD','TOE','SUBSTANTIVE')"),
    ("ingestion_staging_items", "ck_ing_item_status", "status IN ('PENDING','APPROVED','REJECTED','POTENTIAL_DUPLICATE')"),
    ("audit_checklists", "ck_aud_chk_type", "test_type IN ('TOD','TOE','SUBSTANTIVE')"),
    ("audit_checklists", "ck_aud_chk_result", "result IN ('PENDING','PASS','FAIL','NA')"),
    ("observation_rcas", "ck_rca_cat", "category IN ('PEOPLE','PROCESS','SYSTEM_IT','BC_VENDOR','GOVERNANCE')"),
    # P2-05: Date/range & self-reference guards
    ("extension_requests", "ck_ext_dates", "new_target_date > old_target_date"),
    ("audit_timesheets", "ck_ts_man_days", "man_days > 0 AND man_days <= 2.00"),
    ("observations", "ck_obs_no_self_carry", "carried_from_obs_id IS NULL OR carried_from_obs_id <> id"),
    ("standards_library", "ck_std_no_self_supersede", "supersedes_clause_id IS NULL OR supersedes_clause_id <> id"),
    # P2-08: v2.1 display_id regex & quarter checks
    ("kickoff_nominations", "ck_knf_did", "display_id ~ '^KNF-[0-9]{4}-[0-9]{9}$'"),
    ("blocker_shifts", "ck_blk_did", "display_id ~ '^BLK-[0-9]{4}-[0-9]{9}$'"),
    ("kra_scorecards", "ck_kra_did", "display_id ~ '^KRA-[0-9]{4}-[0-9]{9}$'"),
    ("kra_scorecards", "ck_kra_quarter", "quarter IN ('Q1','Q2','Q3','Q4')"),
)


def upgrade() -> None:
    # P2-01, P2-03, P2-07: Unique constraints / partial unique index (idempotent)
    op.execute(
        """
        DO $$
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'uq_bank_policy_version') THEN
                ALTER TABLE bank_policy_config ADD CONSTRAINT uq_bank_policy_version UNIQUE (version);
            END IF;
            IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'uq_csm_control_clause') THEN
                ALTER TABLE control_standard_mapping ADD CONSTRAINT uq_csm_control_clause UNIQUE (control_id, standard_clause_id);
            END IF;
        END $$;
        """
    )
    op.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS uq_dashboard_layouts_user_tab "
        "ON dashboard_layouts (tab_key, user_email) WHERE user_email IS NOT NULL;"
    )

    # P2-02, P2-05, P2-08: CheckConstraints (NOT VALID so existing rows never block upgrade)
    for table, name, expr in CHECKS:
        op.execute(
            f"""
            DO $$
            BEGIN
                IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = '{name}') THEN
                    ALTER TABLE {table} ADD CONSTRAINT {name} CHECK ({expr}) NOT VALID;
                END IF;
            END $$;
            """
        )

    # Part 2D: Hot-path indexes for DB-backed OTP rate limiter
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_otp_challenges_email_created "
        "ON otp_challenges (email, created_at_utc);"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_otp_challenges_ip_created "
        "ON otp_challenges (request_ip, created_at_utc);"
    )


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS ix_otp_challenges_ip_created;")
    op.execute("DROP INDEX IF EXISTS ix_otp_challenges_email_created;")
    for table, name, _ in reversed(CHECKS):
        op.execute(f"ALTER TABLE {table} DROP CONSTRAINT IF EXISTS {name};")
    op.execute("DROP INDEX IF EXISTS uq_dashboard_layouts_user_tab;")
    op.execute("ALTER TABLE control_standard_mapping DROP CONSTRAINT IF EXISTS uq_csm_control_clause;")
    op.execute("ALTER TABLE bank_policy_config DROP CONSTRAINT IF EXISTS uq_bank_policy_version;")
