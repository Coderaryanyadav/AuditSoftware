"""Opt-in Jana Small Finance Bank (JSFB) demo seeder & reset helper.

NEVER called automatically on startup or migrations.
Invoke explicitly via:
    python -m app.cli seed-jana-demo --confirm-demo
    python -m app.cli reset-demo --confirm-reset
"""
from __future__ import annotations

import hashlib
from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy import select, text

from app.core.database import AsyncSessionLocal
from app.core.ids import generate_display_id
from app.core.rbia_engine import RBI_PARA_22_PARAMETERS, SFB_INDUSTRY_BENCHMARK_WEIGHTS
from app.core.time_utils import utc_now
from app.models.foundation import DomainWhitelist, User
from app.models.modules import (
    AuditChecklist,
    AuditIndent,
    ControlStandardMapping,
    MasterCause,
    MasterControl,
    MasterRisk,
    ObservationRca,
    StandardClause,
)
from app.models.rbia import (
    ActionPlan,
    AnnualAuditPlan,
    Audit,
    AuditEntity,
    AuditScopeRisk,
    EntityRiskAssessment,
    MethodologyParameter,
    Observation,
    RbiaMethodology,
)


async def reset_demo_data(keep_email: str = "hia@yourbank.com") -> None:
    """Clear all demo/transactional tables while keeping the primary HIA user & bank domain."""
    keep_domain = keep_email.split("@", 1)[1].lower()
    async with AsyncSessionLocal() as session:
        # Delete in FK-safe child-to-parent order (never touches immutable audit_logs)
        for stmt in [
            "DELETE FROM workpaper_review_notes",
            "DELETE FROM audit_timesheets",
            "DELETE FROM extension_requests",
            "DELETE FROM observation_rcas",
            "DELETE FROM action_plans",
            "DELETE FROM observations",
            "DELETE FROM audit_checklists",
            "DELETE FROM audit_indents",
            "DELETE FROM audit_scope_risks",
            "DELETE FROM audits",
            "DELETE FROM control_standard_mapping",
            "DELETE FROM master_indent_templates",
            "DELETE FROM master_checklist_templates",
            "DELETE FROM master_controls",
            "DELETE FROM master_risks",
            "DELETE FROM master_causes",
            "DELETE FROM ingestion_staging_items",
            "DELETE FROM regulatory_ingestions",
            "DELETE FROM standards_library",
            "DELETE FROM annual_audit_plans",
            "DELETE FROM entity_risk_assessments",
            "DELETE FROM methodology_parameters",
            "DELETE FROM rbia_methodologies",
            "DELETE FROM audit_entities",
            "DELETE FROM auth_sessions WHERE actor_email != :keep_email",
            "DELETE FROM otp_challenges WHERE email != :keep_email",
            "DELETE FROM magic_links",
            "DELETE FROM users WHERE email != :keep_email",
            "DELETE FROM domain_whitelist WHERE domain != :keep_domain",
        ]:
            await session.execute(text(stmt), {"keep_email": keep_email, "keep_domain": keep_domain})
        await session.commit()
    print(f"[OK] Database cleaned — retained only {keep_email} (@{keep_domain}).")


async def seed_jana_demo() -> None:
    """Idempotently seed authentic Jana Small Finance Bank (JSFB) data across all 6 phases."""
    async with AsyncSessionLocal() as session:
        already = (
            await session.execute(
                select(AuditEntity).where(AuditEntity.entity_name.like("Core Banking, UPI%"))
            )
        ).scalars().first()
        if already:
            print("[SKIP] JSFB demo dataset already seeded.")
            return

        year = utc_now().year
        today = date.today()
        tenure_3y_plus = date(2022, 1, 10)

        # 1. Domain & 5 Tier 1 Users (@jana.bank.in)
        dom = (await session.execute(select(DomainWhitelist).where(DomainWhitelist.domain == "jana.bank.in"))).scalar_one_or_none()
        if not dom:
            session.add(DomainWhitelist(domain="jana.bank.in", is_external_vendor_override=False, updated_by_email="hia@jana.bank.in"))

        users_spec = [
            ("hia@jana.bank.in", "Rajeev K (HIA)", "HIA_CAE", "Internal Audit", True),
            ("audit.mgr@jana.bank.in", "JSFB Audit Manager", "Audit_Manager", "Internal Audit", True),
            ("it.auditor@jana.bank.in", "JSFB IS & Digital Auditor", "Auditor", "IS & Digital Audit", True),
            ("acb.chair@jana.bank.in", "JSFB ACB Chairperson", "ACB_Board_ReadOnly", "Audit Committee of the Board", True),
            ("it.admin@jana.bank.in", "JSFB IT SysAdmin", "Sys_Admin", "IT Infrastructure", False),
        ]
        for email, full_name, role, dept, is_af in users_spec:
            exists = (await session.execute(select(User).where(User.email == email))).scalar_one_or_none()
            if not exists:
                session.add(
                    User(
                        display_id=await generate_display_id(session, "USR", year=year),
                        email=email,
                        full_name=full_name,
                        role=role,
                        department=dept,
                        is_audit_function=is_af,
                        audit_tenure_start_date=tenure_3y_plus,
                        is_active=True,
                    )
                )

        # 2. 8 Authentic Jana SFB Auditable Entities (ENT)
        entities_spec = [
            ("Core Banking, UPI & Digital Banking Switch (IT Change Mgmt)", "IT_SYSTEM", "CBS/UPI release & emergency change management (Bengaluru HQ)", "it.head@jana.bank.in", True, False, True, False, False, today - timedelta(days=390)),
            ("Group Loan (JLG Women's Microfinance) — Karnataka Cluster", "REGIONAL_OFFICE", "JLG women's microfinance origination & centre collections", "jlg.head@jana.bank.in", True, True, False, False, False, today - timedelta(days=280)),
            ("Jana Pay Point (Outsourced BC Agent Network)", "OUTSOURCED_BC_VENDOR", "Doorstep BC cash-in/out & Aadhaar eKYC settlement", "bc.head@jana.bank.in", True, True, False, False, True, today - timedelta(days=310)),
            ("Gold Loan & Collateral Valuation Desk", "PRODUCT", "Gold packet purity valuation, vaulting & auction controls", "gold.head@jana.bank.in", True, False, False, False, False, today - timedelta(days=240)),
            ("MSE & Business First Lending Vertical (Rs 1L-50L)", "PRODUCT", "Secured MSE underwriting, cash-flow appraisal & LTV", "mse.head@jana.bank.in", False, True, False, False, False, today - timedelta(days=220)),
            ("Agri Individual & Dairy Financing — Rural Cluster", "BRANCH", "Rural individual agri/dairy loans (38m ceiling breach demo)", "agri.head@jana.bank.in", False, False, False, False, False, today - timedelta(days=38 * 30)),
            ("Digital Video-KYC & Retail Internet Banking (RIB/Positive Pay)", "PRODUCT", "Paperless V-KYC onboarding & Positive Pay >= Rs 50k", "digital.head@jana.bank.in", False, False, True, True, False, None),
            ("Centralized Treasury & Bulk Deposits (Rs 3 Cr+)", "HO_DEPT", "SLR/CRR investments & bulk deposits (Koramangala HQ)", "treasury.head@jana.bank.in", False, True, False, False, False, today - timedelta(days=180)),
        ]
        ent_objs: list[AuditEntity] = []
        for name, etype, act, head, fraud, aml, crit, newline, outsrc, last_dt in entities_spec:
            e = AuditEntity(
                display_id=await generate_display_id(session, "ENT", year=year),
                entity_name=name,
                entity_type=etype,
                business_activity=act,
                department_head_email=head,
                is_fraud_prone=fraud,
                is_aml_cft=aml,
                is_critical_it=crit,
                is_new_business_line=newline,
                is_outsourced=outsrc,
                last_closed_audit_date=last_dt,
            )
            session.add(e)
            ent_objs.append(e)
        await session.flush()

        # 3. ACB-Locked Methodology (MTH)
        mth_sha = hashlib.sha256(b"JSFB/ACB/2026-27/RES-01 signed minutes").hexdigest()
        mth = RbiaMethodology(
            display_id=await generate_display_id(session, "MTH", year=year),
            name="JSFB FY 2026-27 RBIA Methodology",
            version=1,
            status="ACB_APPROVED_LOCKED",
            cutoff_low_max=Decimal("1.66"),
            cutoff_medium_max=Decimal("2.33"),
            acb_resolution_date=date(2026, 4, 15),
            acb_reference_number="JSFB/ACB/2026-27/RES-01",
            acb_minutes_pdf_url="upload://jsfb_acb_res_01.pdf",
            acb_minutes_sha256=mth_sha,
            locked_at_utc=utc_now(),
        )
        session.add(mth)
        await session.flush()

        for p in RBI_PARA_22_PARAMETERS:
            pnum = p["param_number"]
            axis, wt = SFB_INDUSTRY_BENCHMARK_WEIGHTS[pnum]
            session.add(
                MethodologyParameter(
                    methodology_id=mth.id,
                    param_number=pnum,
                    parameter_name=p["parameter_name"],
                    rbi_reference=p["rbi_reference"],
                    axis=axis,
                    scoring_mode=p["default_scoring_mode"],
                    weightage_pct=wt,
                )
            )

        # 4. ERAs & Annual Audit Plan (PLN)
        era_specs = [
            (0, Decimal("2.65"), Decimal("2.10"), "H", "M", "B", "VH", "INCREASING", True, True, 12, "Q1", "TIER_1", False),
            (6, Decimal("2.80"), Decimal("2.90"), "H", "H", "C", "EH", "INCREASING", False, True, 12, "Q1", "TIER_1", False),
            (1, Decimal("2.50"), Decimal("2.05"), "H", "M", "B", "VH", "STABLE", False, False, 12, "Q2", "TIER_2", False),
            (2, Decimal("2.10"), Decimal("2.55"), "M", "H", "F", "VH", "STABLE", False, False, 12, "Q2", "TIER_2", False),
            (3, Decimal("2.05"), Decimal("2.00"), "M", "M", "E", "H", "STABLE", False, False, 12, "Q3", "TIER_3", False),
            (4, Decimal("2.45"), Decimal("1.45"), "H", "L", "A", "H", "STABLE", False, False, 12, "Q3", "TIER_3", False),
            (5, Decimal("1.90"), Decimal("1.35"), "M", "L", "D", "M", "DECREASING", False, False, 24, "Q4", "TIER_3", False),
            (7, Decimal("1.30"), Decimal("1.30"), "L", "L", "G", "L", "STABLE", False, False, 36, "Q4", "TIER_3", True),
        ]
        plan_objs: dict[int, AnnualAuditPlan] = {}
        for idx, inh, ctl, ir, cr, cell, comp, trend, esc, m100, cyc, qtr, tier, surp in era_specs:
            ent = ent_objs[idx]
            era = EntityRiskAssessment(
                display_id=await generate_display_id(session, "ERA", year=year),
                entity_id=ent.id,
                methodology_id=mth.id,
                financial_year="FY 2026-27",
                inherent_numeric_score=inh,
                control_numeric_score=ctl,
                inherent_rating=ir,
                control_rating=cr,
                matrix_cell=cell,
                composite_rating=comp,
                inherent_trend=trend,
                control_trend="STABLE",
                escalated_to_cell_c=esc,
                mandatory_100_pct_testing=m100,
                parameter_inputs_json=[],
            )
            session.add(era)
            await session.flush()

            pln = AnnualAuditPlan(
                display_id=await generate_display_id(session, "PLN", year=year),
                financial_year="FY 2026-27",
                entity_id=ent.id,
                era_id=era.id,
                cycle_months=cyc,
                next_audit_due=(ent.last_closed_audit_date or today) + timedelta(days=cyc * 30),
                planned_quarter=qtr,
                plan_tier=tier,
                mandatory_100_pct_testing=m100,
                is_surprise_check=surp,
                status="PLANNED",
            )
            session.add(pln)
            plan_objs[idx] = pln
        await session.flush()

        # 5. Master Universes (CAU, RSK, CTR), Standards (STD) & CSM
        cau = MasterCause(display_id=await generate_display_id(session, "CAU", year=year), title="Unapproved emergency CBS deployment bypassing CAB", description="Direct production promotion without dual sign-off", category="SYSTEM_IT")
        session.add(cau)
        await session.flush()

        rsk = MasterRisk(display_id=await generate_display_id(session, "RSK", year=year), cause_id=cau.id, risk_event="unapproved emergency production deployments", potential_consequence="CBS/UPI downtime or unauthorized ledger alteration", risk_statement="Risk of CBS/UPI downtime or unauthorized ledger alteration due to unapproved emergency production deployments")
        session.add(rsk)
        await session.flush()

        ctr = MasterControl(display_id=await generate_display_id(session, "CTR", year=year), risk_id=rsk.id, control_title="Automated CAB ticket gate on CBS deployments", control_description="CI/CD blocks merge to prod without CAB approval ID", control_type="PREVENTIVE", automation_level="AUTOMATED", default_control_owner_email="it.head@jana.bank.in")
        session.add(ctr)
        await session.flush()

        stds = [
            ("RBI SFB Directions 2026", "2026", "Para 51J/51K", "RBIA Frequency & Risk Matrix", "Annual audit for H/VH/EH; hard 36-month ceiling."),
            ("RBI Cybersecurity & Resilience Framework 2026", "2026", "Ch-4", "Change Management & Resilience", "Mandatory dual approval for production changes."),
            ("ISO/IEC 27001:2022", "2022", "A.8.32", "Change Management", "Changes to info processing facilities subject to change control."),
            ("DPDP Act 2023", "2023", "Sec 8", "Data Fiduciary Safeguards", "Reasonable security safeguards preventing PII breaches."),
        ]
        for fw, ver, cno, title, req in stds:
            std = StandardClause(display_id=await generate_display_id(session, "STD", year=year), framework_name=fw, version=ver, clause_number=cno, clause_title=title, requirement_text=req)
            session.add(std)
            await session.flush()
            session.add(ControlStandardMapping(display_id=await generate_display_id(session, "CSM", year=year), control_id=ctr.id, standard_clause_id=std.id))

        # 6. Live Audit Engagement (AUD-2026-000000001) on ENT-1
        aud = Audit(
            display_id=await generate_display_id(session, "AUD", year=year),
            entity_id=ent_objs[0].id,
            plan_id=plan_objs[0].id,
            audit_title="Core Banking, UPI & Digital Banking Switch — IT Change Management",
            composite_risk_rating="VH",
            mandatory_100_pct_testing=True,
            audit_spoc_email="it.head@jana.bank.in",
            status="FIELDWORK",
            start_date=today - timedelta(days=10),
            target_end_date=today + timedelta(days=20),
        )
        session.add(aud)
        await session.flush()

        sr1 = AuditScopeRisk(audit_id=aud.id, risk_display_id=rsk.display_id, risk_title="Unauthorized CBS Emergency Deployment", inherent_magnitude=3, inherent_frequency=3, inherent_risk_score=9, inherent_matrix_cell="P1", residual_magnitude=3, residual_frequency=3, residual_risk_score=9, residual_matrix_cell="P1", control_effectiveness="INEFFECTIVE", manager_signed_off=False)
        sr2 = AuditScopeRisk(audit_id=aud.id, risk_display_id=await generate_display_id(session, "RSK", year=year), risk_title="Incomplete Pre-Release UAT Sign-Off", inherent_magnitude=2, inherent_frequency=2, inherent_risk_score=4, inherent_matrix_cell="P5", residual_magnitude=2, residual_frequency=1, residual_risk_score=2, residual_matrix_cell="S1", control_effectiveness="EFFECTIVE", manager_signed_off=True, manager_signed_off_by="audit.mgr@jana.bank.in")
        session.add_all([sr1, sr2])
        await session.flush()

        ind = AuditIndent(audit_id=aud.id, scope_risk_id=sr1.id, display_id=await generate_display_id(session, "IND", year=year), title="Emergency CBS Production Change Logs", request_description="All emergency deployment logs & CAB approvals.", spoc_email="it.head@jana.bank.in", status="OPEN")
        session.add(ind)
        await session.flush()

        session.add_all([
            AuditChecklist(audit_id=aud.id, scope_risk_id=sr1.id, indent_id=ind.id, display_id=await generate_display_id(session, "CHK", year=year), step_title="Verify emergency deployments have dual CAB approval (ToE + Substantive)", test_type="SUBSTANTIVE", population_size=30, sample_size=30, exceptions_count=2, result="FAIL"),
            AuditChecklist(audit_id=aud.id, scope_risk_id=sr2.id, display_id=await generate_display_id(session, "CHK", year=year), step_title="Verify pre-release UAT sign-off for RIB/Positive Pay", test_type="TOE", population_size=12, sample_size=5, exceptions_count=0, result="PASS"),
        ])

        wp_sha = hashlib.sha256(b"raising_wp_cbs_emergency").hexdigest()
        obs = Observation(
            display_id=await generate_display_id(session, "OBS", year=year),
            audit_id=aud.id,
            scope_risk_id=sr1.id,
            title="Unapproved Emergency CBS Production Deployments",
            criteria_condition=f"2 of 30 emergency deployments lacked CAB approval (SHA-256: {wp_sha[:16]}).",
            recommendation="Enforce CI/CD automated CAB approval gate.",
            severity="H",
            is_repeat_finding=True,
            observation_owner_email="it.head@jana.bank.in",
            ownership_status="ACCEPTED",
            raising_workpaper_url="upload://raising_wp_cbs_emergency.pdf",
            status="IN_REMEDIATION",
            due_date=today + timedelta(days=25),
            extension_count=2,
        )
        session.add(obs)
        await session.flush()

        acts = [
            ("DevOps: Block direct merge without CAB ticket", "devops@jana.bank.in", "DevOps", today - timedelta(days=10), "VERIFIED_CLOSED", "upload://act1_closure.pdf"),
            ("InfoSec: Enable SIEM alert on prod deployments", "infosec@jana.bank.in", "InfoSec", today - timedelta(days=5), "VERIFIED_CLOSED", "upload://act2_closure.pdf"),
            ("IT Governance: Update Emergency Change SOP", "itgov@jana.bank.in", "IT Governance", today + timedelta(days=15), "OPEN", None),
            ("CBS Vendor Mgmt: Enforce vendor SLA penalty clause", "vendor@jana.bank.in", "CBS Vendor Mgmt", today + timedelta(days=25), "OPEN", None),
        ]
        for desc, owner, dept, tdate, st, cwp in acts:
            session.add(
                ActionPlan(
                    display_id=await generate_display_id(session, "ACT", year=year),
                    observation_id=obs.id,
                    action_description=desc,
                    action_owner_email=owner,
                    department=dept,
                    target_date=tdate,
                    closure_workpaper_url=cwp,
                    status=st,
                )
            )

        session.add(
            ObservationRca(
                display_id=await generate_display_id(session, "RCA", year=year),
                observation_id=obs.id,
                category="SYSTEM_IT",
                why_summary="No automated CI/CD control enforced CAB ticket verification.",
                promoted_cause_display_id=cau.display_id,
            )
        )

        # 7. Merge all 15 published JSFB policies (STD + CAU + RSK + CTR + CSM)
        jsfb_policies = [
            ("JSFB Governance Policies", "2026", "GOV-01", "Code of Conduct Policy", "Mandatory ethical conduct, conflict-of-interest disclosure, and staff accountability norms.", "GOVERNANCE", "Undisclosed conflict of interest by staff", "Annual signed Code of Conduct attestation"),
            ("JSFB Governance Policies", "2026", "GOV-02", "Board & Senior Management Code of Conduct", "Fiduciary duties and governance standards for Directors and KMPs.", "GOVERNANCE", "Weak tone-at-the-top or related-party breach", "Quarterly Board attestation & compliance review"),
            ("JSFB Governance Policies", "2026", "GOV-03", "Whistleblower Policy / Vigil Mechanism", "Protected reporting channel for fraud, malpractice, and regulatory breaches with ACB oversight.", "GOVERNANCE", "Unreported internal fraud or retaliation", "Confidential ACB-monitored whistleblower hotline"),
            ("JSFB Governance Policies", "2026", "GOV-04", "Anti-Sexual Harassment Policy", "POSH-compliant Internal Committee review and timely resolution of workplace complaints.", "PEOPLE", "Non-compliance with statutory POSH timelines", "Periodic IC training & quarterly case log review"),
            ("JSFB Governance Policies", "2026", "GOV-05", "Materiality of Events/Information Policy", "Timely disclosure of material events under SEBI/RBI listing norms.", "GOVERNANCE", "Delayed disclosure of material financial events", "Pre-disclosure legal & Company Secretary sign-off"),
            ("JSFB Governance Policies", "2026", "GOV-06", "Statutory Auditors Appointment Policy", "RBI-compliant eligibility, rotation, and cooling-off period for statutory auditors.", "GOVERNANCE", "Auditor independence impairment or overdue rotation", "Annual ACB independence & tenure checklist"),
            ("JSFB Customer & Operations", "2026", "OPS-01", "Customer Service Policy", "Fair, transparent service delivery standards and turnaround times across channels.", "PROCESS", "Repeated SLA breaches in branch/digital service", "Monthly TAT dashboard & branch audit sampling"),
            ("JSFB Customer & Operations", "2026", "OPS-02", "Customer Grievance Redressal Policy", "Structured L1-L3 escalation, Principal Nodal Officer tracking, and RBI Ombudsman compliance.", "PROCESS", "Unresolved customer complaints escalating to Ombudsman", "Automated aging tracker & root-cause review"),
            ("JSFB Customer & Operations", "2026", "OPS-03", "Fair Practice Code for Lenders", "Transparent KFS disclosures, interest rates, penal charges, and non-coercive lending terms.", "PROCESS", "Hidden loan charges or missing Key Fact Statement", "Pre-disbursement KFS verification checklist"),
            ("JSFB Customer & Operations", "2026", "OPS-04", "Deposits & Deposit Interest Policy", "Accurate interest accrual, TDS/Form 121 handling, and unclaimed deposit transfer rules.", "PROCESS", "Incorrect interest payout or Form 121/TDS error", "Automated CBS interest-rate parameter reconciliation"),
            ("JSFB Customer & Operations", "2026", "OPS-05", "Safe Deposit Locker Policy & SOP", "Updated RBI locker agreement, dual-custody access logs, and nomination records.", "PROCESS", "Unauthorized locker access or outdated agreement", "Quarterly dual-custody register & KYC verification"),
            ("JSFB Customer & Operations", "2026", "OPS-06", "Customer Privacy & Protection Policy", "DPDP Act 2023 aligned consent, purpose limitation, and personal data safeguards.", "SYSTEM_IT", "Unauthorized exposure of customer PII", "Role-based masking & periodic access recertification"),
            ("JSFB Customer & Operations", "2026", "OPS-07", "Collection of Dues & Repossession Policy", "Ethical recovery agent conduct, advance notice, and fair auction procedures.", "BC_VENDOR", "Coercive recovery or unauthorized third-party agency", "DRA certification check & call-recording audit"),
            ("JSFB Tech & AI Policies", "2026", "TEC-01", "Information Security Policy", "Access control, endpoint hardening, incident response, and CERT-In 6-hour reporting.", "SYSTEM_IT", "Cyber intrusion or delayed CERT-In incident reporting", "24x7 SOC monitoring & quarterly VAPT remediation"),
            ("JSFB Tech & AI Policies", "2026", "TEC-02", "AI, ML & Generative AI Governance Policy", "Model validation, bias checks, human-in-the-loop oversight, and zero sensitive data leakage to public LLMs.", "SYSTEM_IT", "Unvalidated AI output or PII leak to external model", "Approved private-LLM allowlist & human review gate"),
        ]
        for fw, ver, cno, title, req, cat, risk_ev, ctrl_title in jsfb_policies:
            p_std = StandardClause(display_id=await generate_display_id(session, "STD", year=year), framework_name=fw, version=ver, clause_number=cno, clause_title=title, requirement_text=req, is_applicable=True)
            session.add(p_std)
            await session.flush()
            p_cau = MasterCause(display_id=await generate_display_id(session, "CAU", year=year), title=f"Control gap in {title}", description=f"Deviation from JSFB {title} ({cno}).", category=cat)
            session.add(p_cau)
            await session.flush()
            p_rsk = MasterRisk(display_id=await generate_display_id(session, "RSK", year=year), cause_id=p_cau.id, risk_event=risk_ev, potential_consequence="Regulatory penalty, financial loss, or customer harm", risk_statement=f"Risk of Regulatory penalty, financial loss, or customer harm due to {risk_ev}")
            session.add(p_rsk)
            await session.flush()
            p_ctr = MasterControl(display_id=await generate_display_id(session, "CTR", year=year), risk_id=p_rsk.id, control_title=ctrl_title, control_description=f"Key control enforcing JSFB {title} ({cno}).", control_type="PREVENTIVE", automation_level="SEMI_AUTOMATED", default_control_owner_email="hia@jana.bank.in")
            session.add(p_ctr)
            await session.flush()
            session.add(ControlStandardMapping(display_id=await generate_display_id(session, "CSM", year=year), control_id=p_ctr.id, standard_clause_id=p_std.id))

        # 8. Merge upgrade demo rows: pending extension, review note, timesheet
        first_act_id = (await session.execute(text("SELECT id FROM action_plans WHERE status = 'OPEN' ORDER BY id LIMIT 1"))).scalar_one_or_none()
        if first_act_id:
            await session.execute(
                text(
                    "INSERT INTO extension_requests (display_id, action_plan_id, requested_by_email, old_target_date, new_target_date, justification, status) "
                    "VALUES (:did, :aid, 'itgov@jana.bank.in', :old_d, :new_d, 'Awaiting NPCI CTS patch deployment window.', 'PENDING')"
                ),
                {"did": await generate_display_id(session, "ACT", year=year), "aid": first_act_id, "old_d": today + timedelta(days=15), "new_d": today + timedelta(days=35)},
            )
        await session.execute(
            text(
                "INSERT INTO workpaper_review_notes (audit_id, target_module, target_id, author_email, note_text, status) "
                "VALUES (:aid, 'AUD', :tid, 'audit.mgr@jana.bank.in', 'Attach screenshot of CAB exception approval log before closing P1 risk.', 'OPEN')"
            ),
            {"aid": aud.id, "tid": aud.display_id},
        )
        await session.execute(
            text(
                "INSERT INTO audit_timesheets (audit_id, auditor_email, work_date, man_days, notes) "
                "VALUES (:aid, 'it.auditor@jana.bank.in', :wd, 1.00, 'CBS emergency change log extraction & substantive testing')"
            ),
            {"aid": aud.id, "wd": today - timedelta(days=2)},
        )

        await session.commit()
        print("[OK] Seeded unified Jana Small Finance Bank (JSFB) dataset (all 6 phases + 15 policies + upgrades)!")
