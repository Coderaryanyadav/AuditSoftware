"""Add Phase 3 (Universes, Crosswalk, Ingestion), Phase 4 (Fieldwork), Phase 5 (RCA) tables.

ZERO demo data seeded.
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0003_universes_execution_rca"
down_revision = "0002_rbia_modules_and_rbi_params"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "master_causes",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("display_id", sa.CHAR(18), nullable=False, unique=True),
        sa.Column("title", sa.String(240), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("category", sa.String(24), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="ACTIVE"),
        sa.Column("created_at_utc", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.CheckConstraint("display_id ~ '^CAU-[0-9]{4}-[0-9]{9}$'", name="ck_cau_did"),
        sa.CheckConstraint("category IN ('SYSTEM_IT','PROCESS','PEOPLE','BC_VENDOR','GOVERNANCE')", name="ck_cau_cat"),
    )
    op.create_table(
        "master_risks",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("display_id", sa.CHAR(18), nullable=False, unique=True),
        sa.Column("cause_id", sa.BigInteger(), sa.ForeignKey("master_causes.id"), nullable=True),
        sa.Column("risk_event", sa.String(240), nullable=False),
        sa.Column("potential_consequence", sa.Text(), nullable=False),
        sa.Column("risk_statement", sa.Text(), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="ACTIVE"),
        sa.Column("created_at_utc", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.CheckConstraint("display_id ~ '^RSK-[0-9]{4}-[0-9]{9}$'", name="ck_rsk_did"),
    )
    op.create_table(
        "master_controls",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("display_id", sa.CHAR(18), nullable=False, unique=True),
        sa.Column("risk_id", sa.BigInteger(), sa.ForeignKey("master_risks.id"), nullable=True),
        sa.Column("control_title", sa.String(240), nullable=False),
        sa.Column("control_description", sa.Text(), nullable=False),
        sa.Column("control_type", sa.String(20), nullable=False, server_default="PREVENTIVE"),
        sa.Column("automation_level", sa.String(20), nullable=False, server_default="MANUAL"),
        sa.Column("default_control_owner_email", sa.String(320), nullable=True),
        sa.Column("status", sa.String(20), nullable=False, server_default="ACTIVE"),
        sa.Column("created_at_utc", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.CheckConstraint("display_id ~ '^CTR-[0-9]{4}-[0-9]{9}$'", name="ck_ctr_did"),
    )
    op.create_table(
        "master_indent_templates",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("display_id", sa.CHAR(18), nullable=False, unique=True),
        sa.Column("control_id", sa.BigInteger(), sa.ForeignKey("master_controls.id"), nullable=True),
        sa.Column("title", sa.String(240), nullable=False),
        sa.Column("request_description", sa.Text(), nullable=False),
        sa.Column("created_at_utc", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.CheckConstraint("display_id ~ '^IND-[0-9]{4}-[0-9]{9}$'", name="ck_ind_tpl_did"),
    )
    op.create_table(
        "master_checklist_templates",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("display_id", sa.CHAR(18), nullable=False, unique=True),
        sa.Column("control_id", sa.BigInteger(), sa.ForeignKey("master_controls.id"), nullable=True),
        sa.Column("step_title", sa.String(240), nullable=False),
        sa.Column("test_procedure", sa.Text(), nullable=False),
        sa.Column("test_type", sa.String(16), nullable=False, server_default="TOE"),
        sa.Column("created_at_utc", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.CheckConstraint("display_id ~ '^CHK-[0-9]{4}-[0-9]{9}$'", name="ck_chk_tpl_did"),
    )
    op.create_table(
        "standards_library",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("display_id", sa.CHAR(18), nullable=False, unique=True),
        sa.Column("framework_name", sa.String(160), nullable=False),
        sa.Column("version", sa.String(40), nullable=False, server_default="2026"),
        sa.Column("clause_number", sa.String(60), nullable=False),
        sa.Column("clause_title", sa.String(240), nullable=False),
        sa.Column("requirement_text", sa.Text(), nullable=False),
        sa.Column("is_applicable", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at_utc", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.CheckConstraint("display_id ~ '^STD-[0-9]{4}-[0-9]{9}$'", name="ck_std_did"),
    )
    op.create_table(
        "control_standard_mapping",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("display_id", sa.CHAR(18), nullable=False, unique=True),
        sa.Column("control_id", sa.BigInteger(), sa.ForeignKey("master_controls.id", ondelete="CASCADE"), nullable=False),
        sa.Column("standard_clause_id", sa.BigInteger(), sa.ForeignKey("standards_library.id", ondelete="CASCADE"), nullable=False),
        sa.Column("created_at_utc", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.CheckConstraint("display_id ~ '^CSM-[0-9]{4}-[0-9]{9}$'", name="ck_csm_did"),
    )
    op.create_table(
        "regulatory_ingestions",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("display_id", sa.CHAR(18), nullable=False, unique=True),
        sa.Column("framework_name", sa.String(160), nullable=False),
        sa.Column("source_filename", sa.String(240), nullable=False),
        sa.Column("source_sha256", sa.String(64), nullable=False),
        sa.Column("status", sa.String(24), nullable=False, server_default="AI_DRAFT"),
        sa.Column("uploaded_by_email", sa.String(320), nullable=False),
        sa.Column("created_at_utc", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.CheckConstraint("display_id ~ '^ING-[0-9]{4}-[0-9]{9}$'", name="ck_ing_did"),
    )
    op.create_table(
        "ingestion_staging_items",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("ingestion_id", sa.BigInteger(), sa.ForeignKey("regulatory_ingestions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("clause_number", sa.String(60), nullable=False),
        sa.Column("requirement_text", sa.Text(), nullable=False),
        sa.Column("draft_crcic_json", postgresql.JSONB(), nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("duplicate_control_id", sa.BigInteger(), sa.ForeignKey("master_controls.id"), nullable=True),
        sa.Column("similarity_score", sa.String(10), nullable=True),
        sa.Column("status", sa.String(24), nullable=False, server_default="AI_DRAFT"),
        sa.Column("committed_ids_json", postgresql.JSONB(), nullable=True),
    )
    op.create_table(
        "audit_indents",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("display_id", sa.CHAR(18), nullable=False, unique=True),
        sa.Column("audit_id", sa.BigInteger(), sa.ForeignKey("audits.id", ondelete="CASCADE"), nullable=False),
        sa.Column("scope_risk_id", sa.BigInteger(), sa.ForeignKey("audit_scope_risks.id"), nullable=True),
        sa.Column("title", sa.String(240), nullable=False),
        sa.Column("request_description", sa.Text(), nullable=False),
        sa.Column("spoc_email", sa.String(320), nullable=False),
        sa.Column("status", sa.String(24), nullable=False, server_default="OPEN"),
        sa.Column("evidence_file_name", sa.String(240), nullable=True),
        sa.Column("evidence_sha256", sa.String(64), nullable=True),
        sa.Column("uploaded_by_email", sa.String(320), nullable=True),
        sa.Column("uploaded_at_utc", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at_utc", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.CheckConstraint("display_id ~ '^IND-[0-9]{4}-[0-9]{9}$'", name="ck_aud_ind_did"),
    )
    op.create_table(
        "audit_checklists",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("display_id", sa.CHAR(18), nullable=False, unique=True),
        sa.Column("audit_id", sa.BigInteger(), sa.ForeignKey("audits.id", ondelete="CASCADE"), nullable=False),
        sa.Column("scope_risk_id", sa.BigInteger(), sa.ForeignKey("audit_scope_risks.id"), nullable=True),
        sa.Column("indent_id", sa.BigInteger(), sa.ForeignKey("audit_indents.id"), nullable=True),
        sa.Column("step_title", sa.String(240), nullable=False),
        sa.Column("test_type", sa.String(16), nullable=False, server_default="TOE"),
        sa.Column("population_size", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("sample_size", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("exceptions_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("result", sa.String(12), nullable=False, server_default="PENDING"),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at_utc", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.CheckConstraint("display_id ~ '^CHK-[0-9]{4}-[0-9]{9}$'", name="ck_aud_chk_did"),
    )
    op.create_table(
        "observation_rcas",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("display_id", sa.CHAR(18), nullable=False, unique=True),
        sa.Column("observation_id", sa.BigInteger(), sa.ForeignKey("observations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("category", sa.String(24), nullable=False),
        sa.Column("why_summary", sa.Text(), nullable=False),
        sa.Column("promoted_cause_display_id", sa.CHAR(18), nullable=True),
        sa.Column("created_at_utc", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.CheckConstraint("display_id ~ '^RCA-[0-9]{4}-[0-9]{9}$'", name="ck_rca_did"),
    )


def downgrade() -> None:
    for table in (
        "observation_rcas",
        "audit_checklists",
        "audit_indents",
        "ingestion_staging_items",
        "regulatory_ingestions",
        "control_standard_mapping",
        "standards_library",
        "master_checklist_templates",
        "master_indent_templates",
        "master_controls",
        "master_risks",
        "master_causes",
    ):
        op.drop_table(table)
