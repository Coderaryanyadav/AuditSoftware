"""Add schema for top 5 competitive upgrades: carry-forward, extensions, review notes, timesheets, STD lineage."""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0004_competitive_upgrades"
down_revision = "0003_universes_execution_rca"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # #1: Auto Carry-Forward links on observations
    op.add_column("observations", sa.Column("carried_from_obs_id", sa.BigInteger(), nullable=True))
    op.add_column("observations", sa.Column("origin_audit_id", sa.BigInteger(), nullable=True))
    op.create_foreign_key("fk_obs_carried_from", "observations", "observations", ["carried_from_obs_id"], ["id"])
    op.create_foreign_key("fk_obs_origin_audit", "observations", "audits", ["origin_audit_id"], ["id"])
    op.create_index("ix_observations_carried_from_obs_id", "observations", ["carried_from_obs_id"])
    op.create_index("ix_observations_origin_audit_id", "observations", ["origin_audit_id"])

    # #2: Formal Due-Date Extension Requests (Maker-Checker)
    op.create_table(
        "extension_requests",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("display_id", sa.CHAR(18), nullable=False, unique=True),
        sa.Column("action_plan_id", sa.BigInteger(), sa.ForeignKey("action_plans.id"), nullable=False),
        sa.Column("requested_by_email", sa.Text(), nullable=False),
        sa.Column("old_target_date", sa.Date(), nullable=False),
        sa.Column("new_target_date", sa.Date(), nullable=False),
        sa.Column("justification", sa.Text(), nullable=False),
        sa.Column("status", sa.Text(), nullable=False, server_default="PENDING"),
        sa.Column("decided_by_email", sa.Text(), nullable=True),
        sa.Column("decision_note", sa.Text(), nullable=True),
        sa.Column("created_at_utc", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("decided_at_utc", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("status IN ('PENDING', 'APPROVED', 'REJECTED')", name="ck_ext_status"),
    )
    op.create_index("ix_extension_requests_action_plan_id", "extension_requests", ["action_plan_id"])

    # #3: Inline Workpaper Review Notes
    op.create_table(
        "workpaper_review_notes",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("audit_id", sa.BigInteger(), sa.ForeignKey("audits.id"), nullable=False),
        sa.Column("target_module", sa.Text(), nullable=False),
        sa.Column("target_id", sa.Text(), nullable=False),
        sa.Column("author_email", sa.Text(), nullable=False),
        sa.Column("note_text", sa.Text(), nullable=False),
        sa.Column("status", sa.Text(), nullable=False, server_default="OPEN"),
        sa.Column("resolved_by_email", sa.Text(), nullable=True),
        sa.Column("created_at_utc", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("status IN ('OPEN', 'RESOLVED')", name="ck_review_note_status"),
    )
    op.create_index("ix_workpaper_review_notes_audit_id", "workpaper_review_notes", ["audit_id"])

    # #4: Auditor Man-Days Budgeting & Timesheets
    op.add_column("annual_audit_plans", sa.Column("planned_man_days", sa.Numeric(6, 2), nullable=True))
    op.add_column("audits", sa.Column("actual_man_days", sa.Numeric(6, 2), nullable=False, server_default="0.00"))
    op.create_table(
        "audit_timesheets",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("audit_id", sa.BigInteger(), sa.ForeignKey("audits.id"), nullable=False),
        sa.Column("auditor_email", sa.Text(), nullable=False),
        sa.Column("work_date", sa.Date(), nullable=False),
        sa.Column("man_days", sa.Numeric(5, 2), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at_utc", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_audit_timesheets_audit_id", "audit_timesheets", ["audit_id"])

    # #5: RBI Circular Supersession Lineage on standards_library
    op.add_column("standards_library", sa.Column("supersedes_clause_id", sa.BigInteger(), nullable=True))
    op.add_column("standards_library", sa.Column("superseded_at", sa.Date(), nullable=True))
    op.create_foreign_key("fk_std_supersedes", "standards_library", "standards_library", ["supersedes_clause_id"], ["id"])
    op.create_index("ix_standards_library_supersedes_clause_id", "standards_library", ["supersedes_clause_id"])


def downgrade() -> None:
    op.drop_index("ix_standards_library_supersedes_clause_id", table_name="standards_library")
    op.drop_constraint("fk_std_supersedes", "standards_library", type_="foreignkey")
    op.drop_column("standards_library", "superseded_at")
    op.drop_column("standards_library", "supersedes_clause_id")

    op.drop_index("ix_audit_timesheets_audit_id", table_name="audit_timesheets")
    op.drop_table("audit_timesheets")
    op.drop_column("audits", "actual_man_days")
    op.drop_column("annual_audit_plans", "planned_man_days")

    op.drop_index("ix_workpaper_review_notes_audit_id", table_name="workpaper_review_notes")
    op.drop_table("workpaper_review_notes")

    op.drop_index("ix_extension_requests_action_plan_id", table_name="extension_requests")
    op.drop_table("extension_requests")

    op.drop_index("ix_observations_origin_audit_id", table_name="observations")
    op.drop_index("ix_observations_carried_from_obs_id", table_name="observations")
    op.drop_constraint("fk_obs_origin_audit", "observations", type_="foreignkey")
    op.drop_constraint("fk_obs_carried_from", "observations", type_="foreignkey")
    op.drop_column("observations", "origin_audit_id")
    op.drop_column("observations", "carried_from_obs_id")
