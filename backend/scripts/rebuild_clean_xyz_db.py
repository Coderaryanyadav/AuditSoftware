"""Clean-slate unified rebuild for PRAMAAN RBIA (FY 2026-27, XYZ Bank).

Single source of truth aligned with AuditSoftwareManual/:
- Exact 26 entities from Book1.xlsx (ENT-2026-000000001..026)
- Exact 50x5 Master Library from seed_26_ent_50_library.py (CAU/RSK/CTR/IND/CHK)
- 1 ACB_APPROVED_LOCKED Methodology (MTH-2026-000000001) matching Table 1A & 1B
  of RBI_RBIA_Audit_Universe_Scoring_Engine-v4.xlsx/.pdf
- 26 complete pure-Decimal ERAs (ERA-2026-000000001..026) spanning Cells A-I
- 1 coherent FY 2026-27 Annual Audit Plan, 12 linked Audits, Scope Risks (P1-S4),
  Indents, Checklists, Observations (H/M/L across D1 aging buckets), Action Plans,
  RCAs (linked to CAU-* for D4), and Timesheets
- Preserves WORM audit_logs immutability (never weakens or drops triggers)

Run inside backend container:
    docker cp backend/scripts/rebuild_clean_xyz_db.py sfb_rbia_backend:/tmp/rebuild_clean_xyz_db.py
    docker compose exec -T backend env PYTHONPATH=/app python /tmp/rebuild_clean_xyz_db.py
"""
from __future__ import annotations

import asyncio
import hashlib
from datetime import date, timedelta
from decimal import Decimal

from seed_26_ent_50_library import ENTITIES_26, LIBRARY_50
from sqlalchemy import text

from app.core.database import AsyncSessionLocal
from app.core.execution_engine import place_on_mf_matrix
from app.core.rag_engine import index_entire_project
from app.core.rbia_engine import (
    evaluate_risk_exposure,
    next_scheduled_quarter_label,
)
from app.core.remediation_engine import compute_100_point_audit_rating
from app.core.time_utils import ist_today, utc_now
from app.models.modules import (
    AuditChecklist,
    AuditIndent,
    MasterCause,
    MasterChecklistTemplate,
    MasterControl,
    MasterIndentTemplate,
    MasterRisk,
    ObservationRca,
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

FY = "FY 2026-27"
YEAR = 2026

# Table 1A (Inherent = 100%) and Table 1B (Control = 100%) from
# RBI_RBIA_Audit_Universe_Scoring_Engine-v4.xlsx / PDF
METHODOLOGY_PARAMS: list[tuple[int, str, str, str, Decimal]] = [
    (8, "Volume of business and complexity of activities", "Para 22(8)", "INHERENT", Decimal("35.00")),
    (2, "Proposed changes in business lines / focus", "Para 22(2)", "INHERENT", Decimal("25.00")),
    (6, "Industry trends and environmental factors", "Para 22(6)", "INHERENT", Decimal("15.00")),
    (3, "Significant change in management / key personnel", "Para 22(3)", "INHERENT", Decimal("15.00")),
    (9, "Substantial performance variations from budget", "Para 22(9)", "INHERENT", Decimal("10.00")),
    (1, "Previous internal audit reports and compliance", "Para 22(1)", "CONTROL", Decimal("35.00")),
    (4, "Results of latest regulatory examination report", "Para 22(4)", "CONTROL", Decimal("30.00")),
    (5, "Reports of external auditors", "Para 22(5)", "CONTROL", Decimal("20.00")),
    (7, "Time elapsed since last audit", "Para 22(7)", "CONTROL", Decimal("15.00")),
]

# Deterministic parameter score profiles (p8, p2, p6, p3, p9, p1, p4, p5, p7, prior_inh, prior_ctl, last_qtr, months_ago)
# Spread across all 9 cells A-I of the RBI 3x3 Risk Exposure Matrix
ERA_PROFILES: list[tuple[int, int, int, int, int, int, int, int, int, Decimal | None, Decimal | None, str, int]] = [
    (2, 2, 2, 1, 1, 2, 2, 1, 1, Decimal("1.90"), Decimal("1.60"), "Q1", 9),   # 01 Inventory Mgmt -> E/D
    (3, 3, 2, 2, 2, 2, 2, 2, 2, Decimal("2.45"), Decimal("2.10"), "Q2", 14),  # 02 DLP -> B (VH)
    (2, 2, 2, 2, 1, 2, 1, 1, 1, Decimal("2.00"), Decimal("1.50"), "Q1", 10),  # 03 Data Migration -> D (M)
    (2, 2, 2, 2, 2, 2, 2, 2, 1, Decimal("2.00"), Decimal("1.85"), "Q2", 11),  # 04 Unauth Software -> E (H)
    (1, 1, 1, 1, 1, 1, 1, 1, 1, Decimal("1.10"), Decimal("1.00"), "Q3", 6),   # 05 Physical & Env -> G (L)
    (2, 1, 1, 1, 1, 2, 1, 1, 2, Decimal("1.35"), Decimal("1.50"), "Q4", 16),  # 06 Capacity Mgmt -> G (L)
    (2, 2, 3, 2, 1, 2, 2, 2, 2, Decimal("2.05"), Decimal("2.00"), "Q1", 15),  # 07 Secure Config -> E (H)
    (3, 3, 3, 2, 2, 3, 3, 2, 2, Decimal("2.60"), Decimal("2.45"), "Q1", 13),  # 08 Network Mgmt -> C (EH)
    (3, 3, 2, 2, 2, 3, 2, 2, 2, Decimal("2.50"), Decimal("2.25"), "Q2", 15),  # 09 AppSec -> B (VH)
    (2, 2, 2, 2, 2, 2, 2, 2, 2, Decimal("2.00"), Decimal("2.00"), "Q3", 12),  # 10 Audit Logs -> E (H)
    (3, 3, 3, 3, 2, 3, 3, 3, 2, Decimal("2.75"), Decimal("2.70"), "Q1", 18),  # 11 Patch/Vuln/Change -> C (EH)
    (3, 3, 2, 3, 2, 3, 3, 2, 3, Decimal("2.60"), Decimal("2.55"), "Q1", 26),  # 12 User Access Mgmt -> C (EH)
    (2, 1, 2, 1, 1, 2, 1, 2, 1, Decimal("1.50"), Decimal("1.50"), "Q3", 8),   # 13 Teleworking -> G (L)
    (3, 3, 3, 2, 1, 2, 2, 2, 2, Decimal("2.55"), Decimal("2.00"), "Q2", 12),  # 14 Customer Auth -> B (VH)
    (2, 1, 2, 1, 1, 2, 2, 1, 2, Decimal("1.50"), Decimal("1.70"), "Q2", 14),  # 15 Secure Mail -> H (M)
    (1, 1, 1, 1, 1, 2, 2, 2, 1, Decimal("1.00"), Decimal("1.85"), "Q4", 9),   # 16 Removable Media -> H (M)
    (3, 3, 3, 2, 2, 3, 2, 3, 3, Decimal("2.55"), Decimal("2.60"), "Q1", 28),  # 17 Third-Party -> C (EH)
    (2, 2, 2, 1, 1, 1, 1, 1, 1, Decimal("1.75"), Decimal("1.00"), "Q2", 7),   # 18 Crypto -> D (M)
    (3, 2, 2, 2, 2, 1, 1, 1, 1, Decimal("2.35"), Decimal("1.15"), "Q3", 8),   # 19 STP -> A (H)
    (2, 2, 2, 2, 1, 2, 3, 2, 2, Decimal("1.90"), Decimal("2.30"), "Q2", 13),  # 20 Continuous Surv -> E/F
    (3, 2, 3, 2, 1, 2, 1, 1, 1, Decimal("2.40"), Decimal("1.35"), "Q3", 9),   # 21 Threat Defence -> A (H)
    (1, 1, 2, 1, 1, 3, 3, 2, 2, Decimal("1.15"), Decimal("2.50"), "Q4", 19),  # 22 Anti-Phishing -> I (H)
    (2, 2, 3, 2, 1, 3, 3, 2, 2, Decimal("2.05"), Decimal("2.40"), "Q2", 16),  # 23 VAPT -> F (VH)
    (2, 1, 2, 2, 1, 3, 2, 3, 3, None, None, "Q1", 30),                        # 24 Red Teaming -> Baseline (F/I)
    (3, 2, 2, 2, 2, 2, 2, 2, 2, Decimal("2.35"), Decimal("2.00"), "Q2", 11),  # 25 BCP/DR -> B (VH)
    (3, 3, 3, 2, 2, 2, 2, 2, 2, Decimal("2.55"), Decimal("2.00"), "Q1", 10),  # 26 Cyber IR -> B (VH)
]

# Table 1B P7 helper: <=12m -> 1, >12..24m -> 2, >24m -> 3
def _p7_from_months(months_ago: int) -> int:
    if months_ago <= 12:
        return 1
    if months_ago <= 24:
        return 2
    return 3


def _did(prefix: str, n: int) -> str:
    return f"{prefix}-{YEAR}-{n:09d}"


async def main() -> None:
    today = ist_today()
    now = utc_now()

    async with AsyncSessionLocal() as s:
        # 1. Clean slate reset of transactional, universe, planning, execution, remediation, and AI cache tables.
        #    Preserve users, domain_whitelist, bank_policy_config, rbi_para22_catalog, dashboard_tabs/widgets, and WORM audit_logs.
        clear_tables = [
            "evidence_files",
            "report_exports",
            "dashboard_custom_buckets",
            "dashboard_layouts",
            "ai_chat_messages",
            "ai_chat_threads",
            "ai_doc_chunks",
            "workpaper_review_notes",
            "extension_requests",
            "audit_timesheets",
            "audit_co_spocs",
            "observation_rcas",
            "action_plans",
            "observations",
            "audit_checklists",
            "audit_indents",
            "audit_scope_risks",
            "audits",
            "annual_audit_plans",
            "entity_parameter_scores",
            "entity_risk_assessments",
            "methodology_parameters",
            "rbia_methodologies",
            "kickoff_nominations",
            "blocker_shifts",
            "kra_scorecards",
            "ingestion_staging_items",
            "regulatory_ingestions",
            "control_standard_mapping",
            "standards_library",
            "master_checklist_templates",
            "master_indent_templates",
            "master_controls",
            "master_risks",
            "master_causes",
            "audit_entities",
        ]
        for tbl in clear_tables:
            await s.execute(text(f"DELETE FROM {tbl};"))  # noqa: S608

        # Reset id_sequences for 2026 so new records start cleanly from exact next ID
        await s.execute(
            text("DELETE FROM id_sequences WHERE year = :y AND prefix != 'LOG';"),
            {"y": YEAR},
        )

        # 2. Seed exact 26 Entities (ENT-2026-000000001..026)
        entity_objs: list[AuditEntity] = []
        for idx, (name, etype, desc, spoc, is_bc) in enumerate(ENTITIES_26, start=1):
            months_ago = ERA_PROFILES[idx - 1][12]
            ent = AuditEntity(
                display_id=_did("ENT", idx),
                entity_name=name,
                entity_type=etype,
                business_activity=desc,
                department_head_email=spoc,
                is_fraud_prone=(etype == "PRODUCT"),
                is_aml_cft=False,
                is_critical_it=(etype == "IT_SYSTEM"),
                is_outsourced=is_bc,
                last_closed_audit_date=today - timedelta(days=months_ago * 30),
                custom_data={"domain_code": chr(64 + idx), "source": "Book1.xlsx"},
            )
            s.add(ent)
            entity_objs.append(ent)
        await s.flush()

        # 3. Seed exact 50x5 Master Library (CAU, RSK, CTR, IND, CHK)
        cause_objs: list[MasterCause] = []
        risk_objs: list[MasterRisk] = []
        control_objs: list[MasterControl] = []
        for idx, row in enumerate(LIBRARY_50, start=1):
            dom, c_title, c_cat, r_event, consq, ctl_title, ctl_type, auto_lvl, i_title, i_desc, k_title, k_proc, t_type = row
            c = MasterCause(
                display_id=_did("CAU", idx),
                title=f"[{dom}] {c_title}",
                description=f"Domain [{dom}] root vulnerability: {c_title}.",
                category=c_cat,
            )
            s.add(c)
            await s.flush()
            cause_objs.append(c)

            r = MasterRisk(
                display_id=_did("RSK", idx),
                cause_id=c.id,
                risk_event=f"[{dom}] {r_event}",
                potential_consequence=consq,
                risk_statement=f"Risk of {consq} due to [{dom}] {r_event}",
            )
            s.add(r)
            await s.flush()
            risk_objs.append(r)

            ctl = MasterControl(
                display_id=_did("CTR", idx),
                cause_id=c.id,
                risk_id=r.id,
                control_title=f"[{dom}] {ctl_title}",
                control_description=f"Control addressing [{dom}] {c_title}: {ctl_title}.",
                control_type=ctl_type,
                automation_level=auto_lvl,
            )
            s.add(ctl)
            await s.flush()
            control_objs.append(ctl)

            s.add(MasterIndentTemplate(
                display_id=_did("IND", idx),
                control_id=ctl.id,
                title=f"[{dom}] {i_title}",
                request_description=i_desc,
            ))
            s.add(MasterChecklistTemplate(
                display_id=_did("CHK", idx),
                control_id=ctl.id,
                step_title=f"[{dom}] {k_title}",
                test_procedure=k_proc,
                test_type=t_type,
            ))
        await s.flush()

        # 4. Seed 1 ACB_APPROVED_LOCKED Methodology matching Table 1A & 1B
        fake_pdf_sha = hashlib.sha256(b"XYZ_BANK_ACB_MINUTES_FY_2026_27_V4").hexdigest()
        mth = RbiaMethodology(
            display_id=_did("MTH", 1),
            name="XYZ Bank RBIA Methodology (RBI Para 22 v4)",
            version=1,
            status="ACB_APPROVED_LOCKED",
            cutoff_low_max=Decimal("1.66"),
            cutoff_medium_max=Decimal("2.33"),
            acb_resolution_date=date(2026, 4, 1),
            acb_reference_number="ACB/2026-27/RES-01",
            acb_minutes_pdf_url="acb_minutes_fy2026_27.pdf",
            acb_minutes_sha256=fake_pdf_sha,
            locked_at_utc=now,
        )
        s.add(mth)
        await s.flush()

        for p_num, p_name, ref, axis, wt in METHODOLOGY_PARAMS:
            s.add(MethodologyParameter(
                methodology_id=mth.id,
                param_number=p_num,
                parameter_name=p_name,
                rbi_reference=ref,
                axis=axis,
                scoring_mode="QUANTITATIVE_BAND",
                weightage_pct=wt,
                band_criteria_json={},
            ))
        await s.flush()

        # 5. Seed 26 complete pure-Decimal ERAs + entity_parameter_scores
        era_objs: list[EntityRiskAssessment] = []
        era_results = []
        param_meta = {p[0]: (p[3], p[4]) for p in METHODOLOGY_PARAMS}
        for idx, ent in enumerate(entity_objs, start=1):
            p8, p2, p6, p3, p9, p1, p4, p5, _p7_raw, prior_i, prior_c, last_q, m_ago = ERA_PROFILES[idx - 1]
            p7 = _p7_from_months(m_ago)  # Strictly match Table 1B months elapsed rule
            inh_inputs = [(p8, Decimal("35")), (p2, Decimal("25")), (p6, Decimal("15")), (p3, Decimal("15")), (p9, Decimal("10"))]
            ctl_inputs = [(p1, Decimal("35")), (p4, Decimal("30")), (p5, Decimal("20")), (p7, Decimal("15"))]
            ev = evaluate_risk_exposure(
                inh_inputs,
                ctl_inputs,
                prior_inherent_score=prior_i,
                prior_control_score=prior_c,
                cutoff_low_max=Decimal("1.66"),
                cutoff_medium_max=Decimal("2.33"),
            )
            era_results.append(ev)
            param_scores = {8: p8, 2: p2, 6: p6, 3: p3, 9: p9, 1: p1, 4: p4, 5: p5, 7: p7}
            param_json = [
                {"param_number": pn, "score": sc, "axis": param_meta[pn][0], "weightage_pct": str(param_meta[pn][1])}
                for pn, sc in param_scores.items()
            ]
            era = EntityRiskAssessment(
                display_id=_did("ERA", idx),
                entity_id=ent.id,
                methodology_id=mth.id,
                financial_year=FY,
                inherent_numeric_score=ev.inherent_score,
                control_numeric_score=ev.control_score,
                inherent_rating=ev.inherent_rating,
                control_rating=ev.control_rating,
                matrix_cell=ev.matrix_cell,
                composite_rating=ev.composite_rating,
                inherent_trend=ev.inherent_trend,
                control_trend=ev.control_trend,
                escalated_to_cell_c=ev.escalated_to_cell_c,
                mandatory_100_pct_testing=ev.mandatory_100_pct_testing,
                last_audited_quarter=last_q,
                next_scheduled_quarter=next_scheduled_quarter_label(last_q),
                parameter_inputs_json=param_json,
            )
            s.add(era)
            await s.flush()
            era_objs.append(era)

            for pn, sc in param_scores.items():
                axis, wt = param_meta[pn]
                await s.execute(
                    text(
                        "INSERT INTO entity_parameter_scores "
                        "(era_id, parameter_number, raw_metric_value, evidence_ref, verified_by_email) "
                        "VALUES (:era_id, :pn, :val, :ref, :by)"
                    ),
                    {
                        "era_id": era.id,
                        "pn": pn,
                        "val": f"Score {sc}/3 ({axis}, {wt}%)",
                        "ref": "RBI_RBIA_Audit_Universe_Scoring_Engine-v4.xlsx",
                        "by": "manager@xyzbank.in",
                    },
                )

        # 6. Seed 26 Annual Audit Plan items (status strictly derived from audit_specs below)
        audit_specs = [
            (8, "FINALIZED", -95),    # Network Management
            (11, "FINALIZED", -80),   # Patch/Vuln/Change
            (12, "FINALIZED", -70),   # User Access Mgmt
            (17, "FINALIZED", -65),   # Third-Party Arrangements
            (2, "FINALIZED", -50),    # DLP
            (9, "FINALIZED", -40),    # AppSec
            (14, "REPORTING", -25),   # Customer Auth
            (23, "FIELDWORK", -15),   # VAPT Process
            (25, "FIELDWORK", -12),   # BCP/DR
            (26, "FIELDWORK", -10),   # Cyber IR
            (7, "SCOPING", -5),       # Secure Config
            (20, "SCOPING", -3),      # Continuous Surv
        ]
        ent_audit_status = {ent_num: st for ent_num, st, _off in audit_specs}
        quarters = ["Q1", "Q2", "Q3", "Q4"]
        plan_objs: list[AnnualAuditPlan] = []
        for idx, (ent, era, ev) in enumerate(zip(entity_objs, era_objs, era_results, strict=True), start=1):
            cycle_m = ev.cycle_months
            qtr = quarters[(idx - 1) % 4]
            tier = ev.plan_tier
            aud_st = ent_audit_status.get(idx)
            pln_status = "COMPLETED" if aud_st == "FINALIZED" else ("IN_PROGRESS" if aud_st is not None else "PLANNED")
            pln = AnnualAuditPlan(
                display_id=_did("PLN", idx),
                financial_year=FY,
                entity_id=ent.id,
                era_id=era.id,
                cycle_months=cycle_m,
                next_audit_due=today + timedelta(days=cycle_m * 30 - 60),
                planned_quarter=qtr,
                plan_tier=tier,
                mandatory_100_pct_testing=era.mandatory_100_pct_testing,
                is_surprise_check=(ent.is_outsourced or idx == 16),
                status=pln_status,
            )
            s.add(pln)
            plan_objs.append(pln)
        await s.flush()

        # 7. Seed 12 linked Audits covering the highest-priority entities (Q1-Q4 mix)
        audit_objs: list[Audit] = []
        chk_by_audit: dict[int, tuple[int, int]] = {}
        for a_idx, (ent_num, st, start_offset) in enumerate(audit_specs, start=1):
            ent = entity_objs[ent_num - 1]
            era = era_objs[ent_num - 1]
            pln = plan_objs[ent_num - 1]
            aud = Audit(
                display_id=_did("AUD", a_idx),
                entity_id=ent.id,
                plan_id=pln.id,
                audit_title=f"{ent.entity_name} Audit ({FY})",
                composite_risk_rating=era.composite_rating,
                mandatory_100_pct_testing=era.mandatory_100_pct_testing,
                audit_spoc_email=ent.department_head_email,
                status=st,
                control_health_score=None,
                report_rating=None,
                start_date=today + timedelta(days=start_offset),
                target_end_date=today + timedelta(days=start_offset + 30),
                finalized_at_utc=(now - timedelta(days=abs(start_offset) - 20)) if st == "FINALIZED" else None,
            )
            s.add(aud)
            await s.flush()
            audit_objs.append(aud)

            # Link 1 scope risk + 1 indent + 1 checklist per audit
            r1 = risk_objs[(ent_num - 1) % len(risk_objs)]
            mag, freq = (3, 3) if era.composite_rating in ("EH", "VH") else (2, 2)
            mf = place_on_mf_matrix(mag, freq)
            sr = AuditScopeRisk(
                audit_id=aud.id,
                risk_display_id=r1.display_id,
                risk_title=r1.risk_event[:230],
                inherent_magnitude=mag,
                inherent_frequency=freq,
                inherent_risk_score=mf.risk_score,
                inherent_matrix_cell=mf.matrix_cell,
                control_effectiveness="WEAK" if st == "FINALIZED" and ent_num in (8, 11, 17) else "MODERATE",
                manager_signed_off=True,
                manager_signed_off_by="manager@xyzbank.in",
            )
            s.add(sr)
            await s.flush()

            ind = AuditIndent(
                display_id=_did("IND", a_idx),
                audit_id=aud.id,
                scope_risk_id=sr.id,
                title=f"Evidence Pack — {ent.entity_name}",
                request_description=f"Provide primary testing evidence and population extract for {ent.entity_name}.",
                spoc_email=ent.department_head_email,
                status="SUBMITTED" if st in ("FINALIZED", "REPORTING") else "OPEN",
            )
            s.add(ind)
            await s.flush()

            samp = 100 if era.mandatory_100_pct_testing else 25
            excs = 3 if st == "FINALIZED" and ent_num in (8, 11, 17) else (1 if st in ("FINALIZED", "REPORTING") else 0)
            chk_by_audit[a_idx - 1] = (samp, excs)
            s.add(AuditChecklist(
                display_id=_did("CHK", a_idx),
                audit_id=aud.id,
                scope_risk_id=sr.id,
                indent_id=ind.id,
                step_title=f"TOE Testing — {ent.entity_name}",
                test_type="TOE",
                population_size=100,
                sample_size=samp,
                exceptions_count=excs,
                result="FAIL" if excs >= 3 else ("PASS" if st == "FINALIZED" and excs <= 1 else "PENDING"),
                notes=f"Sampled against {r1.display_id}",
            ))

        # 8. Seed 12 Observations (H/M/L spread across D1 aging buckets: >60d, 31-60d, 0-30d, Not Due)
        #    + Action Plans + RCAs linked to CAU-*
        obs_specs = [
            (0, "H", -74, "OPEN", True, 2, "PROCESS", "Unapproved CBS emergency firewall rule changes"),
            (1, "H", -68, "OPEN", True, 2, "SYSTEM_IT", "Critical OS CVEs unpatched beyond 7-day SLA"),
            (3, "H", -45, "IN_REMEDIATION", False, 1, "BC_VENDOR", "Expired vendor VPN accounts left active post-contract"),
            (2, "M", -35, "IN_PROGRESS", True, 2, "PEOPLE", "Separated employee AD accounts active past 24h SLA"),
            (6, "M", -22, "OPEN", False, 0, "SYSTEM_IT", "Missing step-up MFA on high-value IMPS transfers"),
            (0, "M", -14, "IN_REMEDIATION", False, 1, "PROCESS", "Overly permissive ANY-ANY rules in branch VLAN"),
            (4, "L", 12, "OPEN", False, 0, "PROCESS", "Minor DLP policy naming drift across test groups"),
            (5, "M", 18, "IN_PROGRESS", False, 0, "SYSTEM_IT", "SAST warning suppressed without documented exception"),
            (3, "H", -18, "OPEN", False, 1, "BC_VENDOR", "Missing right-to-audit clause in legacy BC addendum"),
            (2, "L", 28, "VERIFIED_CLOSED", False, 0, "GOVERNANCE", "Quarterly IAM recertification minutes archived late"),
            (1, "M", 22, "OPEN", False, 0, "PROCESS", "Retro-CAB sign-off delayed beyond 5 working days"),
            (4, "L", 35, "VERIFIED_CLOSED", False, 0, "PEOPLE", "USB exception renewal log formatted inconsistently"),
        ]
        for o_idx, (aud_i, sev, due_offset, o_status, is_rep, ext_cnt, rca_cat, title) in enumerate(obs_specs, start=1):
            aud = audit_objs[aud_i]
            obs = Observation(
                display_id=_did("OBS", o_idx),
                audit_id=aud.id,
                title=title,
                criteria_condition=f"Testing of {aud.audit_title} identified control deficiency: {title}.",
                recommendation="Implement automated preventive gate, update SOP, and verify closure with evidence.",
                severity=sev,
                is_repeat_finding=is_rep,
                observation_owner_email=aud.audit_spoc_email,
                ownership_status="ACCEPTED",
                raising_workpaper_url=f"wp_obs_{o_idx:03d}.pdf",
                status=o_status,
                due_date=today + timedelta(days=due_offset),
                extension_count=ext_cnt,
            )
            s.add(obs)
            await s.flush()

            act_status = "VERIFIED_CLOSED" if o_status == "VERIFIED_CLOSED" else "OPEN"
            s.add(ActionPlan(
                display_id=_did("ACT", o_idx),
                observation_id=obs.id,
                action_description=f"Remediate {obs.display_id}: {title}",
                action_owner_email=aud.audit_spoc_email,
                department="IT & InfoSec",
                target_date=today + timedelta(days=due_offset),
                status=act_status,
            ))

            cau = cause_objs[(o_idx - 1) % len(cause_objs)]
            s.add(ObservationRca(
                display_id=_did("RCA", o_idx),
                observation_id=obs.id,
                category=rca_cat,
                why_summary=f"Confirmed root cause: {title} ({cau.display_id}).",
                promoted_cause_display_id=cau.display_id,
            ))

        # 8b. Compute REAL Control Health Score & H/M/L Rating from each audit's actual observations + CHK failure rate
        for a_idx, aud in enumerate(audit_objs):
            if aud.status not in ("FINALIZED", "REPORTING"):
                continue
            a_obs = [o for o in obs_specs if o[0] == a_idx]
            h_cnt = sum(1 for o in a_obs if o[1] == "H")
            m_cnt = sum(1 for o in a_obs if o[1] == "M")
            l_cnt = sum(1 for o in a_obs if o[1] == "L")
            r_cnt = sum(1 for o in a_obs if o[4])
            samp, excs = chk_by_audit[a_idx]
            fail_pct = (Decimal(excs) * Decimal("100") / Decimal(max(samp, 1))).quantize(Decimal("0.01"))
            res = compute_100_point_audit_rating(
                high_obs_count=h_cnt,
                medium_obs_count=m_cnt,
                low_obs_count=l_cnt,
                repeat_obs_count=r_cnt,
                chk_failure_rate_pct=fail_pct,
            )
            aud.control_health_score = res["control_health_score"]
            aud.report_rating = res["report_rating"]

        # 9. Sync id_sequences so future API creates never collide
        seq_counts = {
            "ENT": len(entity_objs),
            "CAU": len(cause_objs),
            "RSK": len(risk_objs),
            "CTR": len(control_objs),
            "IND": len(LIBRARY_50),
            "CHK": len(LIBRARY_50),
            "MTH": 1,
            "ERA": len(era_objs),
            "PLN": len(plan_objs),
            "AUD": len(audit_objs),
            "OBS": len(obs_specs),
            "ACT": len(obs_specs),
            "RCA": len(obs_specs),
        }
        for pfx, val in seq_counts.items():
            await s.execute(
                text(
                    "INSERT INTO id_sequences (prefix, year, last_val) VALUES (:p, :y, :v) "
                    "ON CONFLICT (prefix, year) DO UPDATE SET last_val = EXCLUDED.last_val;"
                ),
                {"p": pfx, "y": YEAR, "v": val},
            )

        await s.commit()
        stats = await index_entire_project(s)
        await s.commit()

    print(
        f"[OK] Clean-slate XYZ Bank DB rebuilt: "
        f"ENT=26, LIB=50x5, MTH=1(LOCKED), ERA=26(Cells A-I), PLN=26, AUD=12, OBS=12, ACT=12, RCA=12 | "
        f"RAG={stats}"
    )


if __name__ == "__main__":
    asyncio.run(main())
