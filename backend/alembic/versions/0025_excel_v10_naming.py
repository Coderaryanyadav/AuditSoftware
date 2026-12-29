"""Align existing FY 2026-27 / ENT-2026 / AUD-2026 records to Excel v10-FINAL FY 2627 naming.

Revision ID: 0025_excel_v10_naming
Revises: 0024_entity_disable_date
Create Date: 2026-12-29
"""

from alembic import op

revision = "0025_excel_v10_naming"
down_revision = "0024_entity_disable_date"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        UPDATE audit_entities
        SET display_id = regexp_replace(display_id, '^ENT-20([0-9]{2})-', 'ENT-\\1' || lpad(((substring(display_id from 7 for 2))::int + 1)::text, 2, '0') || '-')
        WHERE display_id ~ '^ENT-20[0-9]{2}-[0-9]{9}$';
        """
    )
    op.execute(
        """
        UPDATE audits
        SET display_id = regexp_replace(display_id, '^AUD-20([0-9]{2})-', 'AUD-\\1' || lpad(((substring(display_id from 7 for 2))::int + 1)::text, 2, '0') || '-')
        WHERE display_id ~ '^AUD-20[0-9]{2}-[0-9]{9}$';
        """
    )
    op.execute(
        """
        UPDATE entity_risk_assessments
        SET financial_year = 'FY ' || substring(financial_year from 6 for 2) || substring(financial_year from 9 for 2)
        WHERE financial_year ~ '^FY 20[0-9]{2}-[0-9]{2}$';
        """
    )


def downgrade() -> None:
    pass
