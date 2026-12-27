"""Apply the FK and audit-log indexes that previously lived only in ops/."""
from alembic import op

revision = "0007_fk_and_log_indexes"
down_revision = "0006_worm_truncate_and_uniques"
branch_labels = None
depends_on = None

STATEMENTS = (
    "CREATE INDEX IF NOT EXISTS ix_auth_sessions_user_id ON auth_sessions (user_id)",
    "CREATE INDEX IF NOT EXISTS ix_audit_entities_parent_entity_id ON audit_entities (parent_entity_id)",
    "CREATE INDEX IF NOT EXISTS ix_methodology_parameters_methodology_id ON methodology_parameters (methodology_id)",
    "CREATE INDEX IF NOT EXISTS ix_entity_risk_assessments_entity_id ON entity_risk_assessments (entity_id)",
    "CREATE INDEX IF NOT EXISTS ix_entity_risk_assessments_methodology_id ON entity_risk_assessments (methodology_id)",
    "CREATE INDEX IF NOT EXISTS ix_annual_audit_plans_entity_id ON annual_audit_plans (entity_id)",
    "CREATE INDEX IF NOT EXISTS ix_annual_audit_plans_era_id ON annual_audit_plans (era_id)",
    "CREATE INDEX IF NOT EXISTS ix_audits_entity_id ON audits (entity_id)",
    "CREATE INDEX IF NOT EXISTS ix_audits_plan_id ON audits (plan_id)",
    "CREATE INDEX IF NOT EXISTS ix_audit_scope_risks_audit_id ON audit_scope_risks (audit_id)",
    "CREATE INDEX IF NOT EXISTS ix_observations_audit_id ON observations (audit_id)",
    "CREATE INDEX IF NOT EXISTS ix_observations_scope_risk_id ON observations (scope_risk_id)",
    "CREATE INDEX IF NOT EXISTS ix_action_plans_observation_id ON action_plans (observation_id)",
    "CREATE INDEX IF NOT EXISTS ix_master_risks_cause_id ON master_risks (cause_id)",
    "CREATE INDEX IF NOT EXISTS ix_master_controls_risk_id ON master_controls (risk_id)",
    "CREATE INDEX IF NOT EXISTS ix_master_indent_templates_control_id ON master_indent_templates (control_id)",
    "CREATE INDEX IF NOT EXISTS ix_master_checklist_templates_control_id ON master_checklist_templates (control_id)",
    "CREATE INDEX IF NOT EXISTS ix_control_standard_mapping_control_id ON control_standard_mapping (control_id)",
    "CREATE INDEX IF NOT EXISTS ix_control_standard_mapping_standard_clause_id ON control_standard_mapping (standard_clause_id)",
    "CREATE INDEX IF NOT EXISTS ix_ingestion_staging_items_ingestion_id ON ingestion_staging_items (ingestion_id)",
    "CREATE INDEX IF NOT EXISTS ix_ingestion_staging_items_duplicate_control_id ON ingestion_staging_items (duplicate_control_id)",
    "CREATE INDEX IF NOT EXISTS ix_audit_indents_audit_id ON audit_indents (audit_id)",
    "CREATE INDEX IF NOT EXISTS ix_audit_indents_scope_risk_id ON audit_indents (scope_risk_id)",
    "CREATE INDEX IF NOT EXISTS ix_audit_checklists_audit_id ON audit_checklists (audit_id)",
    "CREATE INDEX IF NOT EXISTS ix_audit_checklists_scope_risk_id ON audit_checklists (scope_risk_id)",
    "CREATE INDEX IF NOT EXISTS ix_audit_checklists_indent_id ON audit_checklists (indent_id)",
    "CREATE INDEX IF NOT EXISTS ix_observation_rcas_observation_id ON observation_rcas (observation_id)",
    "CREATE INDEX IF NOT EXISTS ix_audit_logs_timestamp_brin ON audit_logs USING brin (timestamp_utc)",
    "CREATE INDEX IF NOT EXISTS ix_audit_logs_actor_action ON audit_logs (actor_email, action_type)",
)


INDEX_NAMES = (
    "ix_auth_sessions_user_id",
    "ix_audit_entities_parent_entity_id",
    "ix_methodology_parameters_methodology_id",
    "ix_entity_risk_assessments_entity_id",
    "ix_entity_risk_assessments_methodology_id",
    "ix_annual_audit_plans_entity_id",
    "ix_annual_audit_plans_era_id",
    "ix_audits_entity_id",
    "ix_audits_plan_id",
    "ix_audit_scope_risks_audit_id",
    "ix_observations_audit_id",
    "ix_observations_scope_risk_id",
    "ix_action_plans_observation_id",
    "ix_master_risks_cause_id",
    "ix_master_controls_risk_id",
    "ix_master_indent_templates_control_id",
    "ix_master_checklist_templates_control_id",
    "ix_control_standard_mapping_control_id",
    "ix_control_standard_mapping_standard_clause_id",
    "ix_ingestion_staging_items_ingestion_id",
    "ix_ingestion_staging_items_duplicate_control_id",
    "ix_audit_indents_audit_id",
    "ix_audit_indents_scope_risk_id",
    "ix_audit_checklists_audit_id",
    "ix_audit_checklists_scope_risk_id",
    "ix_audit_checklists_indent_id",
    "ix_observation_rcas_observation_id",
    "ix_audit_logs_timestamp_brin",
    "ix_audit_logs_actor_action",
)


def upgrade() -> None:
    for statement in STATEMENTS:
        op.execute(statement)


def downgrade() -> None:
    for name in reversed(INDEX_NAMES):
        op.execute(f"DROP INDEX IF EXISTS {name};")
