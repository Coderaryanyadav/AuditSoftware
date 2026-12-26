"""RBIA domain tables and clean Day-1 seed of ONLY the 9 RBI Paragraph 22 parameter definitions.

ZERO demo users, ZERO demo entities, ZERO sample circulars.
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0002_rbia_modules_and_rbi_params"
down_revision = "0001_clean_production_schema"
branch_labels = None
depends_on = None

RBI_PARA_22_SEED = [
    (1, "Previous internal audit reports & compliance", "Para 22(1)", "CONTROL", "QUANTITATIVE_BAND", "0.00"),
    (2, "Proposed changes in business lines / focus", "Para 22(2)", "INHERENT", "BINARY_CHECKLIST", "0.00"),
    (3, "Significant change in management / key personnel", "Para 22(3)", "INHERENT", "BINARY_CHECKLIST", "0.00"),
    (4, "Results of latest regulatory examination report", "Para 22(4)", "CONTROL", "BINARY_CHECKLIST", "0.00"),
    (5, "Reports of external auditors", "Para 22(5)", "CONTROL", "BINARY_CHECKLIST", "0.00"),
    (6, "Industry trends & environmental factors", "Para 22(6)", "INHERENT", "BINARY_CHECKLIST", "0.00"),
    (7, "Time elapsed since last audit", "Para 22(7)", "CONTROL", "QUANTITATIVE_BAND", "0.00"),
    (8, "Volume of business & complexity of activities", "Para 22(8)", "INHERENT", "QUANTITATIVE_BAND", "0.00"),
    (9, "Substantial performance variations from budget", "Para 22(9)", "INHERENT", "QUANTITATIVE_BAND", "0.00"),
]


def upgrade() -> None:
    op.create_table(
        "rbi_para22_catalog",
        sa.Column("param_number", sa.Integer(), primary_key=True),
        sa.Column("parameter_name", sa.String(240), nullable=False),
        sa.Column("rbi_reference", sa.String(40), nullable=False),
        sa.Column("default_axis", sa.String(16), nullable=False),
        sa.Column("default_scoring_mode", sa.String(24), nullable=False),
        sa.Column("default_weightage_pct", sa.Numeric(5, 2), nullable=False, server_default="0.00"),
    )
    for num, name, ref, axis, mode, weight in RBI_PARA_22_SEED:
        op.execute(
            sa.text(
                "INSERT INTO rbi_para22_catalog "
                "(param_number, parameter_name, rbi_reference, default_axis, default_scoring_mode, default_weightage_pct) "
                "VALUES (:num, :name, :ref, :axis, :mode, CAST(:weight AS NUMERIC(5,2))) ON CONFLICT DO NOTHING"
            ).bindparams(num=num, name=name, ref=ref, axis=axis, mode=mode, weight=weight)
        )

    op.create_table(
        "custom_field_definitions",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("target_module", sa.CHAR(3), nullable=False),
        sa.Column("field_key", sa.String(80), nullable=False),
        sa.Column("label", sa.String(160), nullable=False),
        sa.Column("field_type", sa.String(20), nullable=False),
        sa.Column("options_json", postgresql.JSONB(), nullable=True),
        sa.Column("is_required", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at_utc", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.UniqueConstraint("target_module", "field_key", name="uq_cfd_module_key"),
        sa.CheckConstraint("target_module IN ('ENT','AUD','OBS')", name="ck_cfd_module"),
        sa.CheckConstraint("field_type IN ('TEXT','NUMBER','DROPDOWN','DATE','FILE')", name="ck_cfd_type"),
    )

    op.create_table(
        "audit_entities",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("display_id", sa.CHAR(18), nullable=False, unique=True),
        sa.Column("entity_name", sa.String(240), nullable=False),
        sa.Column("entity_type", sa.String(40), nullable=False),
        sa.Column("parent_entity_id", sa.BigInteger(), sa.ForeignKey("audit_entities.id"), nullable=True),
        sa.Column("business_activity", sa.Text(), nullable=False),
        sa.Column("department_head_email", sa.String(320), nullable=False),
        sa.Column("is_fraud_prone", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("is_aml_cft", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("is_critical_it", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("is_new_business_line", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("is_outsourced", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("last_closed_audit_date", sa.Date(), nullable=True),
        sa.Column("custom_data", postgresql.JSONB(), nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("created_at_utc", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.CheckConstraint("display_id ~ '^ENT-[0-9]{4}-[0-9]{9}$'", name="ck_entities_did"),
    )

    op.create_table(
        "rbia_methodologies",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("display_id", sa.CHAR(18), nullable=False, unique=True),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("status", sa.String(30), nullable=False, server_default="DRAFT"),
        sa.Column("cutoff_low_max", sa.Numeric(4, 2), nullable=False, server_default="1.66"),
        sa.Column("cutoff_medium_max", sa.Numeric(4, 2), nullable=False, server_default="2.33"),
        sa.Column("acb_resolution_date", sa.Date(), nullable=True),
        sa.Column("acb_reference_number", sa.String(120), nullable=True),
        sa.Column("acb_minutes_pdf_url", sa.Text(), nullable=True),
        sa.Column("acb_minutes_sha256", sa.String(64), nullable=True),
        sa.Column("locked_at_utc", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at_utc", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.CheckConstraint("display_id ~ '^MTH-[0-9]{4}-[0-9]{9}$'", name="ck_mth_did"),
        sa.CheckConstraint("status IN ('DRAFT','HIA_REVIEWED','ACB_APPROVED_LOCKED','ARCHIVED')", name="ck_mth_status"),
    )

    op.create_table(
        "methodology_parameters",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("methodology_id", sa.BigInteger(), sa.ForeignKey("rbia_methodologies.id", ondelete="CASCADE"), nullable=False),
        sa.Column("param_number", sa.Integer(), nullable=False),
        sa.Column("parameter_name", sa.String(240), nullable=False),
        sa.Column("rbi_reference", sa.String(60), nullable=True),
        sa.Column("axis", sa.String(16), nullable=False),
        sa.Column("scoring_mode", sa.String(24), nullable=False),
        sa.Column("weightage_pct", sa.Numeric(5, 2), nullable=False, server_default="0.00"),
        sa.Column("band_criteria_json", postgresql.JSONB(), nullable=False, server_default=sa.text("'{}'::jsonb")),
    )

    op.create_table(
        "entity_risk_assessments",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("display_id", sa.CHAR(18), nullable=False, unique=True),
        sa.Column("entity_id", sa.BigInteger(), sa.ForeignKey("audit_entities.id"), nullable=False),
        sa.Column("methodology_id", sa.BigInteger(), sa.ForeignKey("rbia_methodologies.id"), nullable=False),
        sa.Column("financial_year", sa.String(12), nullable=False),
        sa.Column("inherent_numeric_score", sa.Numeric(4, 2), nullable=False),
        sa.Column("control_numeric_score", sa.Numeric(4, 2), nullable=False),
        sa.Column("inherent_rating", sa.CHAR(1), nullable=False),
        sa.Column("control_rating", sa.CHAR(1), nullable=False),
        sa.Column("matrix_cell", sa.CHAR(1), nullable=False),
        sa.Column("composite_rating", sa.String(2), nullable=False),
        sa.Column("inherent_trend", sa.String(16), nullable=False, server_default="STABLE"),
        sa.Column("control_trend", sa.String(16), nullable=False, server_default="STABLE"),
        sa.Column("escalated_to_cell_c", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("mandatory_100_pct_testing", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("parameter_inputs_json", postgresql.JSONB(), nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("is_hia_override", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("override_justification", sa.Text(), nullable=True),
        sa.Column("created_at_utc", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.CheckConstraint("display_id ~ '^ERA-[0-9]{4}-[0-9]{9}$'", name="ck_era_did"),
    )

    op.create_table(
        "annual_audit_plans",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("display_id", sa.CHAR(18), nullable=False, unique=True),
        sa.Column("financial_year", sa.String(12), nullable=False),
        sa.Column("entity_id", sa.BigInteger(), sa.ForeignKey("audit_entities.id"), nullable=False),
        sa.Column("era_id", sa.BigInteger(), sa.ForeignKey("entity_risk_assessments.id"), nullable=False),
        sa.Column("cycle_months", sa.Integer(), nullable=False),
        sa.Column("next_audit_due", sa.Date(), nullable=True),
        sa.Column("planned_quarter", sa.String(8), nullable=False),
        sa.Column("plan_tier", sa.String(16), nullable=False),
        sa.Column("mandatory_100_pct_testing", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("is_surprise_check", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("status", sa.String(24), nullable=False, server_default="PLANNED"),
        sa.CheckConstraint("display_id ~ '^PLN-[0-9]{4}-[0-9]{9}$'", name="ck_pln_did"),
    )

    op.create_table(
        "audits",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("display_id", sa.CHAR(18), nullable=False, unique=True),
        sa.Column("entity_id", sa.BigInteger(), sa.ForeignKey("audit_entities.id"), nullable=False),
        sa.Column("plan_id", sa.BigInteger(), sa.ForeignKey("annual_audit_plans.id"), nullable=True),
        sa.Column("audit_title", sa.String(240), nullable=False),
        sa.Column("composite_risk_rating", sa.String(2), nullable=True),
        sa.Column("mandatory_100_pct_testing", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("audit_spoc_email", sa.String(320), nullable=False),
        sa.Column("status", sa.String(24), nullable=False, server_default="SCOPING"),
        sa.Column("control_health_score", sa.Numeric(5, 2), nullable=True),
        sa.Column("report_rating", sa.CHAR(1), nullable=True),
        sa.Column("start_date", sa.Date(), nullable=True),
        sa.Column("target_end_date", sa.Date(), nullable=True),
        sa.Column("finalized_at_utc", sa.DateTime(timezone=True), nullable=True),
        sa.Column("custom_data", postgresql.JSONB(), nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("created_at_utc", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.CheckConstraint("display_id ~ '^AUD-[0-9]{4}-[0-9]{9}$'", name="ck_aud_did"),
        sa.CheckConstraint("report_rating IS NULL OR report_rating IN ('H','M','L')", name="ck_aud_rating_hml"),
    )

    op.create_table(
        "audit_scope_risks",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("audit_id", sa.BigInteger(), sa.ForeignKey("audits.id", ondelete="CASCADE"), nullable=False),
        sa.Column("risk_display_id", sa.CHAR(18), nullable=False),
        sa.Column("risk_title", sa.String(240), nullable=False),
        sa.Column("inherent_magnitude", sa.Integer(), nullable=False),
        sa.Column("inherent_frequency", sa.Integer(), nullable=False),
        sa.Column("inherent_risk_score", sa.Integer(), nullable=False),
        sa.Column("inherent_matrix_cell", sa.String(2), nullable=False),
        sa.Column("residual_magnitude", sa.Integer(), nullable=True),
        sa.Column("residual_frequency", sa.Integer(), nullable=True),
        sa.Column("residual_risk_score", sa.Integer(), nullable=True),
        sa.Column("residual_matrix_cell", sa.String(2), nullable=True),
        sa.Column("control_effectiveness", sa.String(24), nullable=True),
        sa.Column("manager_signed_off", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("manager_signed_off_by", sa.String(320), nullable=True),
    )

    op.create_table(
        "observations",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("display_id", sa.CHAR(18), nullable=False, unique=True),
        sa.Column("audit_id", sa.BigInteger(), sa.ForeignKey("audits.id"), nullable=False),
        sa.Column("scope_risk_id", sa.BigInteger(), sa.ForeignKey("audit_scope_risks.id"), nullable=True),
        sa.Column("title", sa.String(240), nullable=False),
        sa.Column("criteria_condition", sa.Text(), nullable=False),
        sa.Column("recommendation", sa.Text(), nullable=False),
        sa.Column("severity", sa.CHAR(1), nullable=False),
        sa.Column("is_repeat_finding", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("observation_owner_email", sa.String(320), nullable=False),
        sa.Column("ownership_status", sa.String(20), nullable=False, server_default="PENDING"),
        sa.Column("raising_workpaper_url", sa.Text(), nullable=False),
        sa.Column("status", sa.String(28), nullable=False, server_default="OPEN"),
        sa.Column("due_date", sa.Date(), nullable=True),
        sa.Column("extension_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("custom_data", postgresql.JSONB(), nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("issued_at_utc", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.CheckConstraint("display_id ~ '^OBS-[0-9]{4}-[0-9]{9}$'", name="ck_obs_did"),
        sa.CheckConstraint("severity IN ('H','M','L')", name="ck_obs_severity_hml"),
    )

    op.create_table(
        "action_plans",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("display_id", sa.CHAR(18), nullable=False, unique=True),
        sa.Column("observation_id", sa.BigInteger(), sa.ForeignKey("observations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("action_description", sa.Text(), nullable=False),
        sa.Column("action_owner_email", sa.String(320), nullable=False),
        sa.Column("department", sa.String(120), nullable=False),
        sa.Column("target_date", sa.Date(), nullable=False),
        sa.Column("management_comments", sa.Text(), nullable=True),
        sa.Column("closure_evidence_url", sa.Text(), nullable=True),
        sa.Column("closure_workpaper_url", sa.Text(), nullable=True),
        sa.Column("status", sa.String(32), nullable=False, server_default="OPEN"),
        sa.CheckConstraint("display_id ~ '^ACT-[0-9]{4}-[0-9]{9}$'", name="ck_act_did"),
    )

    op.create_table(
        "dashboard_layouts",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("display_id", sa.CHAR(18), nullable=False, unique=True),
        sa.Column("user_email", sa.String(320), nullable=True),
        sa.Column("tab_key", sa.String(10), nullable=False),
        sa.Column("is_official_default", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("layout_json", postgresql.JSONB(), nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("updated_at_utc", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
    )


def downgrade() -> None:
    for table in (
        "dashboard_layouts",
        "action_plans",
        "observations",
        "audit_scope_risks",
        "audits",
        "annual_audit_plans",
        "entity_risk_assessments",
        "methodology_parameters",
        "rbia_methodologies",
        "audit_entities",
        "custom_field_definitions",
        "rbi_para22_catalog",
    ):
        op.drop_table(table)
