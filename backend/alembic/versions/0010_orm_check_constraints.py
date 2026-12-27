"""Add missing ORM CheckConstraints on core tables (P1-06)."""
from __future__ import annotations

from alembic import op

revision = "0010_orm_check_constraints"
down_revision = "0009_policy_checks_and_sequences"
branch_labels = None
depends_on = None

CONSTRAINTS = (
    ("users", "ck_users_role", "role IN ('HIA_CAE','Audit_Manager','Auditor','ACB_Board_ReadOnly','Sys_Admin')"),
    ("audit_entities", "ck_entities_type", "entity_type IN ('HO_DEPT','BRANCH','REGIONAL_OFFICE','IT_SYSTEM','PRODUCT','OUTSOURCED_BC_VENDOR')"),
    ("methodology_parameters", "ck_mp_axis", "axis IN ('INHERENT','CONTROL','SPLIT')"),
    ("entity_risk_assessments", "ck_era_cell", "matrix_cell IN ('A','B','C','D','E','F','G','H','I')"),
    ("audits", "ck_aud_status", "status IN ('SCOPING','FIELDWORK','REPORTING','FINALIZED')"),
    ("action_plans", "ck_act_status", "status IN ('OPEN','SUBMITTED_FOR_VERIFICATION','VERIFIED_CLOSED','REOPENED')"),
)


def upgrade() -> None:
    for table, name, expr in CONSTRAINTS:
        op.execute(
            f"""
            DO $$
            BEGIN
                IF NOT EXISTS (
                    SELECT 1 FROM pg_constraint WHERE conname = '{name}'
                ) THEN
                    ALTER TABLE {table} ADD CONSTRAINT {name} CHECK ({expr}) NOT VALID;
                END IF;
            END $$;
            """
        )


def downgrade() -> None:
    for table, name, _ in reversed(CONSTRAINTS):
        op.execute(f"ALTER TABLE {table} DROP CONSTRAINT IF EXISTS {name};")
