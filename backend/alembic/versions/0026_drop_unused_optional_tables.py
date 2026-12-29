"""Drop unused optional dashboard_custom_buckets and evidence_files tables.

Revision ID: 0026_drop_unused_optional_tables
Revises: 0025_excel_v10_naming
Create Date: 2026-12-29
"""

from alembic import op

revision = "0026_drop_unused_optional_tables"
down_revision = "0025_excel_v10_naming"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("DROP TABLE IF EXISTS dashboard_custom_buckets CASCADE;")
    op.execute("DROP TABLE IF EXISTS evidence_files CASCADE;")


def downgrade() -> None:
    pass
