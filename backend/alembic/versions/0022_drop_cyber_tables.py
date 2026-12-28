"""Drop separate Chapter V cyber_* tables (no longer required).

Revision ID: 0022_drop_cyber_tables
Revises: 0021_dashboard_evidence_tables
Create Date: 2026-12-29
"""

from alembic import op

revision = "0022_drop_cyber_tables"
down_revision = "0021_dashboard_evidence_tables"
branch_labels = None
depends_on = None

_CYBER_TABLES = (
    "cyber_checklist_responses",
    "cyber_checklists",
    "cyber_audit_findings",
    "cyber_control_causes",
    "cyber_control_risks",
    "cyber_risk_causes",
    "cyber_controls",
    "cyber_risks",
    "cyber_causes",
    "cyber_domains",
    "cyber_seed_runs",
)


def upgrade() -> None:
    for tbl in _CYBER_TABLES:
        op.execute(f"DROP TABLE IF EXISTS {tbl} CASCADE;")


def downgrade() -> None:
    # Intentionally irreversible: module removed per product requirement.
    pass
