"""Add Chapter V (A-Z) Cybersecurity Intelligence schema (9 tables + 3 M:N links)."""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0015_cyber_chapter_v_intel"
down_revision = "0014_trgm_and_kra_policy"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "cyber_seed_runs",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("seed_version", sa.String(40), nullable=False, unique=True),
        sa.Column("dataset_sha256", sa.String(64), nullable=False),
        sa.Column("stats_json", postgresql.JSONB(), nullable=False, server_default="{}"),
        sa.Column("executed_at_utc", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()")),
    )

    op.create_table(
        "cyber_domains",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("code", sa.CHAR(1), nullable=False, unique=True),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("section_ref", sa.String(80), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("regulatory_status", sa.String(40), nullable=False, server_default="REGULATORY_REVIEW_REQUIRED"),
        sa.Column("is_reference_data", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("seed_version", sa.String(40), nullable=False, server_default="1.0.0"),
        sa.Column("created_at_utc", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()")),
        sa.CheckConstraint("code ~ '^[A-Z]$'", name="ck_cyber_dom_code"),
    )

    op.create_table(
        "cyber_causes",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("code", sa.String(24), nullable=False, unique=True),
        sa.Column("domain_id", sa.BigInteger(), sa.ForeignKey("cyber_domains.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("title", sa.String(280), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("root_cause_category", sa.String(40), nullable=False),
        sa.Column("technical_explanation", sa.Text(), nullable=False),
        sa.Column("operational_explanation", sa.Text(), nullable=False),
        sa.Column("contributing_conditions", sa.Text(), nullable=False),
        sa.Column("applicable_asset_types", sa.String(240), nullable=False),
        sa.Column("relevant_threat_scenarios", sa.Text(), nullable=False),
        sa.Column("source_reference", sa.String(240), nullable=False),
        sa.Column("is_reference_data", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("seed_version", sa.String(40), nullable=False, server_default="1.0.0"),
        sa.Column("created_at_utc", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()")),
        sa.CheckConstraint(
            "root_cause_category IN ('Human error','Process failure','Technology failure',"
            "'Configuration weakness','Governance failure','Third-party failure',"
            "'Physical security weakness','Environmental factors','Insider threats','External threats')",
            name="ck_cyber_cause_cat",
        ),
    )
    op.create_index("ix_cyber_causes_domain_id", "cyber_causes", ["domain_id"])
    op.create_index("ix_cyber_causes_cat", "cyber_causes", ["root_cause_category"])

    op.create_table(
        "cyber_risks",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("code", sa.String(24), nullable=False, unique=True),
        sa.Column("domain_id", sa.BigInteger(), sa.ForeignKey("cyber_domains.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("title", sa.String(280), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("threat_actor", sa.String(160), nullable=False),
        sa.Column("vulnerability_exploited", sa.Text(), nullable=False),
        sa.Column("attack_scenario", sa.Text(), nullable=False),
        sa.Column("affected_assets", sa.String(240), nullable=False),
        sa.Column("confidentiality_impact", sa.CHAR(1), nullable=False),
        sa.Column("integrity_impact", sa.CHAR(1), nullable=False),
        sa.Column("availability_impact", sa.CHAR(1), nullable=False),
        sa.Column("financial_impact", sa.String(120), nullable=False),
        sa.Column("operational_impact", sa.String(160), nullable=False),
        sa.Column("regulatory_impact", sa.String(160), nullable=False),
        sa.Column("reputational_impact", sa.String(160), nullable=False),
        sa.Column("likelihood", sa.Integer(), nullable=False),
        sa.Column("impact_severity", sa.Integer(), nullable=False),
        sa.Column("inherent_score", sa.Numeric(5, 2), nullable=False),
        sa.Column("matrix_cell", sa.String(2), nullable=False),
        sa.Column("inherent_rating_hml", sa.CHAR(1), nullable=False),
        sa.Column("residual_score", sa.Numeric(5, 2), nullable=True),
        sa.Column("residual_rating_hml", sa.CHAR(1), nullable=True),
        sa.Column("is_reference_data", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("seed_version", sa.String(40), nullable=False, server_default="1.0.0"),
        sa.Column("created_at_utc", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()")),
        sa.CheckConstraint("likelihood IN (1,2,3)", name="ck_cyber_risk_like"),
        sa.CheckConstraint("impact_severity IN (1,2,3)", name="ck_cyber_risk_imp"),
        sa.CheckConstraint("inherent_rating_hml IN ('H','M','L')", name="ck_cyber_risk_hml"),
        sa.CheckConstraint("matrix_cell IN ('P1','P2','P3','P4','P5','S1','S2','S3','S4')", name="ck_cyber_risk_cell"),
        sa.CheckConstraint("residual_rating_hml IS NULL OR residual_rating_hml IN ('H','M','L')", name="ck_cyber_risk_res_hml"),
    )
    op.create_index("ix_cyber_risks_domain_id", "cyber_risks", ["domain_id"])
    op.create_index("ix_cyber_risks_hml", "cyber_risks", ["inherent_rating_hml"])

    op.create_table(
        "cyber_controls",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("code", sa.String(24), nullable=False, unique=True),
        sa.Column("domain_id", sa.BigInteger(), sa.ForeignKey("cyber_domains.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("title", sa.String(280), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("control_objective", sa.Text(), nullable=False),
        sa.Column("control_nature", sa.String(16), nullable=False),
        sa.Column("control_category", sa.String(16), nullable=False),
        sa.Column("implementation_guidance", sa.Text(), nullable=False),
        sa.Column("responsible_role", sa.String(120), nullable=False),
        sa.Column("implementation_frequency", sa.String(60), nullable=False),
        sa.Column("required_evidence", sa.Text(), nullable=False),
        sa.Column("testing_methodology", sa.Text(), nullable=False),
        sa.Column("expected_outcome", sa.Text(), nullable=False),
        sa.Column("effectiveness_criteria", sa.Text(), nullable=False),
        sa.Column("regulatory_reference", sa.String(240), nullable=False),
        sa.Column("mapping_type", sa.String(40), nullable=False, server_default="DERIVED_GUIDANCE"),
        sa.Column("standards_map_json", postgresql.JSONB(), nullable=False, server_default="{}"),
        sa.Column("is_reference_data", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("seed_version", sa.String(40), nullable=False, server_default="1.0.0"),
        sa.Column("created_at_utc", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()")),
        sa.CheckConstraint("control_nature IN ('PREVENTIVE','DETECTIVE','CORRECTIVE')", name="ck_cyber_ctl_nature"),
        sa.CheckConstraint("control_category IN ('ADMINISTRATIVE','TECHNICAL','PHYSICAL')", name="ck_cyber_ctl_cat"),
    )
    op.create_index("ix_cyber_controls_domain_id", "cyber_controls", ["domain_id"])
    op.create_index("ix_cyber_controls_nature", "cyber_controls", ["control_nature"])

    op.create_table(
        "cyber_risk_causes",
        sa.Column("risk_id", sa.BigInteger(), sa.ForeignKey("cyber_risks.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("cause_id", sa.BigInteger(), sa.ForeignKey("cyber_causes.id", ondelete="CASCADE"), primary_key=True),
    )
    op.create_table(
        "cyber_control_risks",
        sa.Column("control_id", sa.BigInteger(), sa.ForeignKey("cyber_controls.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("risk_id", sa.BigInteger(), sa.ForeignKey("cyber_risks.id", ondelete="CASCADE"), primary_key=True),
    )
    op.create_table(
        "cyber_control_causes",
        sa.Column("control_id", sa.BigInteger(), sa.ForeignKey("cyber_controls.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("cause_id", sa.BigInteger(), sa.ForeignKey("cyber_causes.id", ondelete="CASCADE"), primary_key=True),
    )

    op.create_table(
        "cyber_audit_findings",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("code", sa.String(24), nullable=False, unique=True),
        sa.Column("domain_id", sa.BigInteger(), sa.ForeignKey("cyber_domains.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("cause_id", sa.BigInteger(), sa.ForeignKey("cyber_causes.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("risk_id", sa.BigInteger(), sa.ForeignKey("cyber_risks.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("control_id", sa.BigInteger(), sa.ForeignKey("cyber_controls.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("title", sa.String(280), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("evidence_required", sa.Text(), nullable=False),
        sa.Column("detection_method", sa.Text(), nullable=False),
        sa.Column("expected_condition", sa.Text(), nullable=False),
        sa.Column("observed_condition_placeholder", sa.Text(), nullable=False),
        sa.Column("severity_hml", sa.CHAR(1), nullable=False),
        sa.Column("audit_recommendation", sa.Text(), nullable=False),
        sa.Column("remediation_guidance", sa.Text(), nullable=False),
        sa.Column("is_scenario_indicator", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("seed_version", sa.String(40), nullable=False, server_default="1.0.0"),
        sa.Column("created_at_utc", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()")),
        sa.CheckConstraint("severity_hml IN ('H','M','L')", name="ck_cyber_fnd_hml"),
    )
    op.create_index("ix_cyber_findings_domain_id", "cyber_audit_findings", ["domain_id"])

    op.create_table(
        "cyber_checklists",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("code", sa.String(24), nullable=False, unique=True),
        sa.Column("domain_id", sa.BigInteger(), sa.ForeignKey("cyber_domains.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("control_id", sa.BigInteger(), sa.ForeignKey("cyber_controls.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("risk_id", sa.BigInteger(), sa.ForeignKey("cyber_risks.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("question", sa.Text(), nullable=False),
        sa.Column("audit_objective", sa.Text(), nullable=False),
        sa.Column("verification_procedure", sa.Text(), nullable=False),
        sa.Column("evidence_to_collect", sa.Text(), nullable=False),
        sa.Column("acceptance_criteria", sa.Text(), nullable=False),
        sa.Column("response_type", sa.String(32), nullable=False, server_default="YES_NO_NA"),
        sa.Column("applicable_frequency", sa.String(60), nullable=False),
        sa.Column("mandatory_flag", sa.String(12), nullable=False, server_default="MANDATORY"),
        sa.Column("is_reference_data", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("seed_version", sa.String(40), nullable=False, server_default="1.0.0"),
        sa.Column("created_at_utc", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()")),
        sa.CheckConstraint("mandatory_flag IN ('MANDATORY','OPTIONAL')", name="ck_cyber_chk_mand"),
    )
    op.create_index("ix_cyber_checklists_domain_id", "cyber_checklists", ["domain_id"])

    op.create_table(
        "cyber_checklist_responses",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("checklist_id", sa.BigInteger(), sa.ForeignKey("cyber_checklists.id", ondelete="CASCADE"), nullable=False),
        sa.Column("assessment_scope", sa.String(80), nullable=False, server_default="BANK_WIDE"),
        sa.Column("response_status", sa.String(20), nullable=False, server_default="NOT_ASSESSED"),
        sa.Column("effectiveness", sa.String(24), nullable=False, server_default="NOT_EVALUATED"),
        sa.Column("evidence_url", sa.Text(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("risk_accepted_by_email", sa.String(320), nullable=True),
        sa.Column("assessed_by_email", sa.String(320), nullable=False),
        sa.Column("updated_at_utc", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()")),
        sa.UniqueConstraint("checklist_id", "assessment_scope", name="uq_cyber_resp_chk_scope"),
        sa.CheckConstraint("response_status IN ('NOT_ASSESSED','COMPLIANT','PARTIAL','NON_COMPLIANT','NA')", name="ck_cyber_resp_status"),
        sa.CheckConstraint("effectiveness IN ('NOT_EVALUATED','EFFECTIVE','PARTIALLY_EFFECTIVE','INEFFECTIVE')", name="ck_cyber_resp_eff"),
    )
    op.create_index("ix_cyber_resp_chk_id", "cyber_checklist_responses", ["checklist_id"])


def downgrade() -> None:
    op.drop_table("cyber_checklist_responses")
    op.drop_table("cyber_checklists")
    op.drop_table("cyber_audit_findings")
    op.drop_table("cyber_control_causes")
    op.drop_table("cyber_control_risks")
    op.drop_table("cyber_risk_causes")
    op.drop_table("cyber_controls")
    op.drop_table("cyber_risks")
    op.drop_table("cyber_causes")
    op.drop_table("cyber_domains")
    op.drop_table("cyber_seed_runs")
