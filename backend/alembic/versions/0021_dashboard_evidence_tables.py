"""Add Blueprint v2.1 dedicated tables: dashboard_tabs, dashboard_widgets, dashboard_custom_buckets, evidence_files.

Revision ID: 0021_dashboard_evidence_tables
Revises: 0020_era_quarter_rollforward
Create Date: 2026-12-29
"""
from __future__ import annotations

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision = "0021_dashboard_evidence_tables"
down_revision = "0020_era_quarter_rollforward"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "dashboard_tabs",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("tab_key", sa.String(10), nullable=False, unique=True),
        sa.Column("tab_title", sa.String(120), nullable=False),
        sa.Column("display_order", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
    )
    for key, title, order in (
        ("D1", "Observations & Aging", 1),
        ("D2", "Audit Plan & 36-Month Coverage", 2),
        ("D3", "Risk Exposure Matrix & Health", 3),
        ("D4", "RCA Pareto & Escalations", 4),
        ("D5", "MAP Closure, Staff Tenure & Locks", 5),
    ):
        op.execute(
            sa.text(
                "INSERT INTO dashboard_tabs (tab_key, tab_title, display_order) "
                "VALUES (:k, :t, :o) ON CONFLICT (tab_key) DO NOTHING"
            ).bindparams(k=key, t=title, o=order)
        )

    op.create_table(
        "dashboard_widgets",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("widget_key", sa.String(64), nullable=False, unique=True),
        sa.Column("tab_key", sa.String(10), sa.ForeignKey("dashboard_tabs.tab_key", ondelete="CASCADE"), nullable=False),
        sa.Column("title", sa.String(140), nullable=False),
        sa.Column("widget_type", sa.String(24), nullable=False),
        sa.Column("default_x", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("default_y", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("default_w", sa.Integer(), nullable=False, server_default="6"),
        sa.Column("default_h", sa.Integer(), nullable=False, server_default="4"),
    )
    for wk, tk, title, wt, dx, dy, dw, dh in (
        ("d1_kpis", "D1", "Open OBS KPIs (H/M/L)", "KPI", 0, 0, 12, 2),
        ("d1_by_owner", "D1", "Open OBS by Dept Head", "BAR", 0, 2, 6, 4),
        ("d1_aging", "D1", "Overdue Aging Buckets", "BAR", 6, 2, 6, 4),
        ("d2_plan_vs_actual", "D2", "Plan vs Actual (Q1-Q4)", "BAR", 0, 0, 8, 4),
        ("d2_ceiling", "D2", "36-Month Ceiling Watchlist", "KPI", 8, 0, 4, 4),
        ("d3_matrix", "D3", "3x3 Risk Exposure Matrix (A-I)", "HEATMAP", 0, 0, 8, 5),
        ("d3_health", "D3", "Avg Control Health Score", "KPI", 8, 0, 4, 5),
        ("d4_rca_pareto", "D4", "RCA Pareto by Category", "BAR", 0, 0, 8, 4),
        ("d4_escalations", "D4", "Repeat & Extension Watch", "KPI", 8, 0, 4, 4),
        ("d5_map_closure", "D5", "MAP Closure %", "KPI", 0, 0, 6, 3),
        ("d5_tenure", "D5", "Audit Staff Tenure & ACB Lock", "KPI", 6, 0, 6, 3),
    ):
        op.execute(
            sa.text(
                "INSERT INTO dashboard_widgets (widget_key, tab_key, title, widget_type, default_x, default_y, default_w, default_h) "
                "VALUES (:wk, :tk, :t, :wt, :dx, :dy, :dw, :dh) ON CONFLICT (widget_key) DO NOTHING"
            ).bindparams(wk=wk, tk=tk, t=title, wt=wt, dx=dx, dy=dy, dw=dw, dh=dh)
        )

    op.create_table(
        "dashboard_custom_buckets",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("tab_key", sa.String(10), sa.ForeignKey("dashboard_tabs.tab_key", ondelete="CASCADE"), nullable=False),
        sa.Column("bucket_label", sa.String(80), nullable=False),
        sa.Column("min_days", sa.Integer(), nullable=False),
        sa.Column("max_days", sa.Integer(), nullable=True),
        sa.Column("created_by_email", sa.String(320), nullable=False),
        sa.Column("created_at_utc", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    op.create_table(
        "evidence_files",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("linked_table", sa.String(40), nullable=False),
        sa.Column("linked_record_id", sa.String(64), nullable=False, index=True),
        sa.Column("workpaper_category", sa.String(32), nullable=False, server_default="EVIDENCE"),
        sa.Column("safe_filename", sa.String(255), nullable=False),
        sa.Column("sha256", sa.String(64), nullable=False),
        sa.Column("vault_algo", sa.String(32), nullable=True),
        sa.Column("size_bytes", sa.BigInteger(), nullable=False, server_default="0"),
        sa.Column("uploaded_by_email", sa.String(320), nullable=False),
        sa.Column("uploaded_at_utc", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("metadata_json", postgresql.JSONB(), nullable=False, server_default=sa.text("'{}'::jsonb")),
    )


def downgrade() -> None:
    op.drop_table("evidence_files")
    op.drop_table("dashboard_custom_buckets")
    op.drop_table("dashboard_widgets")
    op.drop_table("dashboard_tabs")
