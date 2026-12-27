"""Rich, realistic, API-first clean-slate seeder for XYZ Small Finance Bank Ltd. (xyzbank.in).

Populates every PRAMAAN module with multi-branch, multi-department, multi-scenario data:
- 7 Tier 1 users (all roles + inactive ex-auditor) & @xyzbank.in domain whitelist
- Custom field definitions (ENT, AUD, OBS)
- 5 CAU causes (all categories), 6 RSK risks, 6 CTR controls, 3 IND & 3 CHK templates
- 4 STD regulatory clauses across 2 frameworks + 4 CSM mappings
- 2 Regulatory Ingestions (DOCX + PDF) with auto-extracted staging items
- 9 Audit Entities (IT, Branches, HO Depts, Regional Office, Outsourced BC, Day-1 unaudited, 36m watchlist & breach)
- 1 locked SFB benchmark methodology + 1 cloned v2 DRAFT methodology
- 7 ERAs across Risk Exposure Matrix cells + auto-generated Annual Audit Plan
- 3 Audits (1 FINALIZED, 1 FIELDWORK active with open INDs/CHKs, 1 SCOPING with pending sign-off)
- Multiple H/M/L Observations (including repeat finding), child ACTs, RCAs, promoted CAU, due-date extension request
- v2.1 Zero-Stall: 2 KNF nominations, 2 BLK blocker-shifts, 3 KRA scorecards (Green/Amber/Orange), cron sweep
- Dashboard layouts (D1 personal + official lock, D3 personal)
- Dispatches real OTP & Magic Link emails to Mailpit / dev SMTP when SMTP_HOST is configured
- Exports & verifies DOCX, PPTX, PDF, ACB Board Pack PPTX/PDF, CSV Audit Logs, Full-Bank ZIP + fixtures into ./xyzbank_data/
"""
from __future__ import annotations

import argparse
import asyncio
import csv
import fcntl
import hashlib
import io
import os
import shutil
import sys
import zipfile
from datetime import timedelta
from pathlib import Path

import httpx
from docx import Document
from pptx import Presentation
from reportlab.pdfgen import canvas
from sqlalchemy import select, text

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.config import get_settings
from app.core.database import AsyncSessionLocal
from app.core.ids import generate_display_id
from app.core.security import generate_opaque_token, sha256_hex
from app.core.time_utils import ist_today, utc_now
from app.models.foundation import AuthSession, DomainWhitelist, User

DOMAIN = "xyzbank.in"
FY = "2026-27"
FY_LABEL = "FY 2026-27"

USERS = [
    ("hia@xyzbank.in", "Arundhati Rao", "HIA_CAE", "Internal Audit", True, True, 900),
    ("manager@xyzbank.in", "Vikram Menon", "Audit_Manager", "Internal Audit", True, True, 650),
    ("auditor@xyzbank.in", "Neha Kulkarni", "Auditor", "Internal Audit", True, True, 420),
    ("auditor2@xyzbank.in", "Rohan Deshmukh", "Auditor", "Internal Audit", True, True, 210),
    ("acb.board@xyzbank.in", "Rajeshwari Iyer", "ACB_Board_ReadOnly", "Audit Committee of Board", True, True, 1100),
    ("sysadmin@xyzbank.in", "Karthik Nair", "Sys_Admin", "IT Infrastructure", False, True, 500),
    ("ex.auditor@xyzbank.in", "Meera Joshi", "Auditor", "Internal Audit", True, False, 1200),
]


def _make_pdf(title: str, lines: list[str]) -> bytes:
    buf = io.BytesIO()
    c = canvas.Canvas(buf)
    c.setFont("Helvetica-Bold", 14)
    c.drawString(50, 780, title)
    c.setFont("Helvetica", 10)
    y = 750
    for line in lines:
        c.drawString(50, y, line)
        y -= 18
        if y < 60:
            c.showPage()
            c.setFont("Helvetica", 10)
            y = 780
    c.save()
    return buf.getvalue()


def _make_docx(title: str, paragraphs: list[str]) -> bytes:
    doc = Document()
    doc.add_heading(title, level=1)
    for p in paragraphs:
        doc.add_paragraph(p)
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def _make_pptx(title: str, bullets: list[str]) -> bytes:
    prs = Presentation()
    slide = prs.slides.add_slide(prs.slide_layouts[1])
    slide.shapes.title.text = title
    tf = slide.shapes.placeholders[1].text_frame
    for idx, b in enumerate(bullets):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.text = b
    buf = io.BytesIO()
    prs.save(buf)
    return buf.getvalue()


def _make_csv(rows: list[list[str]]) -> bytes:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerows(rows)
    return buf.getvalue().encode("utf-8")


async def reset_database(*, reset_audit_logs: bool, upload_dir: Path) -> None:
    app_tables = [
        "kra_scorecards",
        "blocker_shifts",
        "kickoff_nominations",
        "audit_timesheets",
        "workpaper_review_notes",
        "extension_requests",
        "observation_rcas",
        "action_plans",
        "observations",
        "audit_checklists",
        "audit_indents",
        "audit_scope_risks",
        "audits",
        "annual_audit_plans",
        "entity_risk_assessments",
        "methodology_parameters",
        "rbia_methodologies",
        "audit_entities",
        "custom_field_definitions",
        "dashboard_layouts",
        "ingestion_staging_items",
        "regulatory_ingestions",
        "control_standard_mapping",
        "standards_library",
        "master_checklist_templates",
        "master_indent_templates",
        "master_controls",
        "master_risks",
        "master_causes",
        "bank_policy_config",
        "auth_sessions",
        "magic_links",
        "otp_challenges",
        "users",
        "domain_whitelist",
    ]
    async with AsyncSessionLocal() as session:
        existing = {
            r[0]
            for r in (
                await session.execute(text("SELECT tablename FROM pg_tables WHERE schemaname = 'public'"))
            ).fetchall()
        }
        to_truncate = [t for t in app_tables if t in existing]
        if to_truncate:
            await session.execute(text(f"TRUNCATE TABLE {', '.join(to_truncate)} RESTART IDENTITY CASCADE;"))
        if reset_audit_logs:
            print("[WARN] --reset-audit-logs enabled: truncating audit_logs partitions via migrator role.")
            await session.execute(text("ALTER TABLE audit_logs DISABLE TRIGGER trg_audit_logs_no_truncate;"))
            await session.execute(text("TRUNCATE TABLE audit_logs;"))
            await session.execute(text("ALTER TABLE audit_logs ENABLE TRIGGER trg_audit_logs_no_truncate;"))
        await session.execute(text("UPDATE id_sequences SET last_val = 0 WHERE year = :yr"), {"yr": utc_now().year})
        await session.commit()

    if upload_dir.exists():
        for child in upload_dir.iterdir():
            if child.is_dir():
                shutil.rmtree(child)
            else:
                child.unlink()
    upload_dir.mkdir(parents=True, exist_ok=True)
    print(f"[OK] Clean reset complete: truncated {len(to_truncate)} tables, zeroed id_sequences ({utc_now().year}).")


async def bootstrap_users_and_sessions() -> dict[str, str]:
    tokens: dict[str, str] = {}
    now = utc_now()
    async with AsyncSessionLocal() as session:
        session.add(
            DomainWhitelist(domain=DOMAIN, is_external_vendor_override=False, updated_by_email="hia@xyzbank.in")
        )
        await session.flush()

        for email, full_name, role, dept, is_audit, is_active, tenure_days in USERS:
            did = await generate_display_id(session, "USR", year=now.year)
            user = User(
                display_id=did,
                email=email,
                full_name=full_name,
                role=role,
                department=dept,
                is_audit_function=is_audit,
                audit_tenure_start_date=ist_today() - timedelta(days=tenure_days),
                is_active=is_active,
            )
            session.add(user)
            await session.flush()
            if is_active and role not in tokens:
                raw_token = generate_opaque_token()
                session.add(
                    AuthSession(
                        token_hash=sha256_hex(raw_token),
                        session_tier="PORTAL",
                        user_id=user.id,
                        actor_email=user.email,
                        actor_role=user.role,
                        is_audit_function=user.is_audit_function,
                        last_activity_utc=now,
                        expires_at_utc=now + timedelta(hours=2),
                        is_revoked=False,
                    )
                )
                tokens[role] = raw_token

        await session.commit()
    print(f"[OK] Bootstrapped @{DOMAIN} + {len(USERS)} users (6 active, 1 inactive ex-auditor).")
    return tokens


def _check(resp: httpx.Response, expected: tuple[int, ...] | int, label: str) -> dict | list | bytes:
    ok = (expected,) if isinstance(expected, int) else expected
    if resp.status_code not in ok:
        raise RuntimeError(f"[{label}] HTTP {resp.status_code}: {resp.text[:500]}")
    print(f"  [HTTP {resp.status_code}] {label}")
    ct = resp.headers.get("content-type", "")
    if "application/json" in ct:
        return resp.json()
    return resp.content


async def run_api_seed_and_verify(base_url: str, out_dir: Path) -> None:
    settings = get_settings()
    cookie_name = settings.session_cookie_name
    tokens = await bootstrap_users_and_sessions()
    out_dir.mkdir(parents=True, exist_ok=True)
    origin_hdr = {"Origin": settings.frontend_origin.rstrip("/")}
    today = ist_today()

    def client_for(role: str) -> httpx.AsyncClient:
        return httpx.AsyncClient(
            base_url=base_url.rstrip("/"),
            cookies={cookie_name: tokens[role]},
            headers=origin_hdr,
            timeout=30.0,
        )

    async with client_for("HIA_CAE") as hia, client_for("Audit_Manager") as mgr, client_for("Auditor") as aud_cli:
        # 1. Policy Config
        _check(
            await hia.put(
                "/api/v1/admin/policy-config",
                json={
                    "bank_name": "XYZ Small Finance Bank Ltd.",
                    "primary_domain": DOMAIN,
                    "financial_year_start_month": 4,
                    "currency_symbol": "₹",
                    "low_max": "1.66",
                    "medium_max": "2.33",
                    "high_max": "3.00",
                    "freq_eh_vh_h_months": 12,
                    "freq_medium_months": 24,
                    "freq_low_months": 36,
                    "regulatory_ceiling_months": 36,
                    "ceiling_watch_months": 30,
                    "ceiling_warn_months": 33,
                    "fin_low_max_inr": "1000000.00",
                    "fin_med_max_inr": "10000000.00",
                    "rbi_fmr_threshold_inr": "100000.00",
                    "customer_high_threshold": 100,
                    "deduct_high_obs": "15.00",
                    "deduct_med_obs": "5.00",
                    "deduct_low_obs": "1.00",
                    "deduct_repeat_obs": "5.00",
                    "deduct_chk_fail_per_pct": "0.50",
                    "high_obs_anti_dilution_cap": "69.99",
                    "extension_abuse_threshold": 2,
                    "staff_tenure_min_years": 3,
                    "otp_ttl_minutes": 5,
                    "otp_max_attempts": 3,
                    "session_timeout_minutes": 30,
                    "magic_link_expiry_days": 7,
                    "acb_resolution_note": "ACB/XYZ/2026-27/01 — Approved FY 2026-27 RBIA Policy",
                },
            ),
            200,
            "PUT /admin/policy-config",
        )

        # 2. Custom Fields
        for cf in [
            {"target_module": "ENT", "field_key": "branch_tier", "label": "Branch Tier", "field_type": "DROPDOWN", "options_json": ["Metro", "Urban", "Semi-Urban", "Rural"], "is_required": False},
            {"target_module": "AUD", "field_key": "rbi_inspection_ref", "label": "RBI Inspection Ref", "field_type": "TEXT", "is_required": False},
            {"target_module": "OBS", "field_key": "exposure_inr", "label": "Financial Exposure (INR)", "field_type": "NUMBER", "is_required": False},
        ]:
            _check(await hia.post("/api/v1/admin/custom-fields", json=cf), 201, f"POST /admin/custom-fields ({cf['field_key']})")

        # 3. Master Universes (all 5 CAU categories, 6 RSK, 6 CTR, 3 IND, 3 CHK)
        causes_in = [
            ("Unpatched Core Banking Middleware", "SYSTEM_IT"),
            ("Manual Cash Vault Reconciliation", "PROCESS"),
            ("Inadequate Maker-Checker Training", "PEOPLE"),
            ("Unmonitored BC Field Agent KYC", "BC_VENDOR"),
            ("Delayed Policy Exception Escalation", "GOVERNANCE"),
        ]
        cau_ids = []
        for title, cat in causes_in:
            r = _check(await hia.post("/api/v1/universes/causes", json={"title": title, "category": cat}), 201, f"POST /universes/causes ({cat})")
            cau_ids.append(r["id"])

        risks_in = [
            (cau_ids[0], "Privileged access misuse in CBS", "Unauthorized fund transfers and RBI penalty"),
            (cau_ids[1], "Dual-custody bypass in branch vault", "Cash shortage or misappropriation"),
            (cau_ids[2], "Incomplete CKYC verification on account open", "AML/CFT regulatory non-compliance"),
            (cau_ids[3], "Dormant BC terminal misuse", "Fraudulent micro-banking onboarding"),
            (cau_ids[4], "Delayed treasury stop-loss breach reporting", "Unhedged interest rate / liquidity loss"),
            (cau_ids[0], "Unapproved emergency production DDL change", "Core database corruption and outage"),
        ]
        rsk_ids = []
        for cid, ev, cons in risks_in:
            r = _check(await hia.post("/api/v1/universes/risks", json={"cause_id": cid, "risk_event": ev, "potential_consequence": cons}), 201, "POST /universes/risks")
            rsk_ids.append(r["id"])

        controls_in = [
            (rsk_ids[0], "Maker-Checker Privileged Access Review", "Quarterly reconciliation of CBS admin roles vs HR.", "DETECTIVE", "SEMI_AUTOMATED", "ciso@xyzbank.in"),
            (rsk_ids[1], "Daily Joint Vault Cash Count", "Branch manager and cashier dual-signed cash register.", "PREVENTIVE", "MANUAL", "branch.fort@xyzbank.in"),
            (rsk_ids[2], "Automated CKYC Deduplication Engine", "Real-time PAN/Aadhaar screening before activation.", "PREVENTIVE", "AUTOMATED", "aml.head@xyzbank.in"),
            (rsk_ids[3], "BC Agent Biometric Heartbeat Check", "Weekly deactivation of inactive BC agent terminals.", "CORRECTIVE", "SEMI_AUTOMATED", "bc.ops@xyzbank.in"),
            (rsk_ids[4], "Treasury VaR & Stop-Loss Alert", "Automated daily breach report sent to ALCO.", "DETECTIVE", "AUTOMATED", "treasury.head@xyzbank.in"),
            (rsk_ids[5], "CI/CD Schema Change Approval Gate", "CAB approval ticket mandatory before prod DDL.", "PREVENTIVE", "AUTOMATED", "cto@xyzbank.in"),
        ]
        ctr_ids = []
        for rid, title, desc, ctype, auto, owner in controls_in:
            r = _check(
                await hia.post(
                    "/api/v1/universes/controls",
                    json={"risk_id": rid, "control_title": title, "control_description": desc, "control_type": ctype, "automation_level": auto, "default_control_owner_email": owner},
                ),
                201,
                f"POST /universes/controls ({ctype})",
            )
            ctr_ids.append(r["id"])

        for cid, title, desc in [
            (ctr_ids[0], "CBS Admin Role Extract", "Signed quarterly privileged user dump."),
            (ctr_ids[1], "Vault Dual-Custody Log", "Scanned last 30 days of vault register."),
            (ctr_ids[2], "KYC Exception Report", "Accounts opened with pending OVD documents."),
        ]:
            _check(await hia.post("/api/v1/universes/indents", json={"control_id": cid, "title": title, "request_description": desc}), 201, "POST /universes/indents")

        for cid, title, proc, ttype in [
            (ctr_ids[0], "Verify maker-checker sign-off on elevated roles", "Match privileged IDs to CAB tickets.", "TOE"),
            (ctr_ids[1], "Re-perform surprise physical cash count", "Count cash in vault vs CBS GL balance.", "SUBSTANTIVE"),
            (ctr_ids[2], "Inspect AML risk categorization design", "Review board-approved KYC policy matrix.", "TOD"),
        ]:
            _check(await hia.post("/api/v1/universes/checklists", json={"control_id": cid, "step_title": title, "test_procedure": proc, "test_type": ttype}), 201, f"POST /universes/checklists ({ttype})")

        # 4. Crosswalk (2 frameworks, 4 clauses, 4 mappings)
        clauses_in = [
            ("RBI Master Direction - IT Governance", "2026", "Para 14(2)", "Privileged Access Management", "Least privilege & quarterly review of admin access."),
            ("RBI Master Direction - IT Governance", "2026", "Para 21(1)", "Change Management Controls", "Segregation of duties between dev and prod deployments."),
            ("RBI KYC / AML Master Direction", "2026", "Para 16(a)", "Customer Due Diligence", "Verify identity before enabling debit transactions."),
            ("RBI KYC / AML Master Direction", "2026", "Para 38(c)", "Periodic KYC Updation", "Risk-based KYC refresh for high/medium/low customers."),
        ]
        std_ids = []
        for fw, ver, cno, ctitle, req in clauses_in:
            r = _check(await hia.post("/api/v1/crosswalk/clauses", json={"framework_name": fw, "version": ver, "clause_number": cno, "clause_title": ctitle, "requirement_text": req}), 201, f"POST /crosswalk/clauses ({cno})")
            std_ids.append(r["id"])

        for ctr_i, std_i in [(0, 0), (5, 1), (2, 2), (3, 3)]:
            _check(await hia.post("/api/v1/crosswalk/mappings", json={"control_id": ctr_ids[ctr_i], "standard_clause_id": std_ids[std_i]}), 201, "POST /crosswalk/mappings")

        # 5. Regulatory Ingestions (DOCX + PDF both auto-stage clauses!)
        circular_docx = _make_docx(
            "XYZ Bank — RBI IT Outsourcing Circular 2026",
            [
                "Circular Ref: RBI/2026-27/IT-09",
                "Clause 1.1: Critical IT vendors must undergo annual SOC 2 Type II or IS audit.",
                "Clause 1.2: Dual control required for all privileged database schema changes.",
                "Clause 1.3: Exit strategy and clean data repatriation tested annually.",
            ],
        )
        _check(
            await hia.post(
                "/api/v1/ingestions/upload",
                data={"framework_name": "RBI IT Outsourcing 2026"},
                files={"file": ("rbi_it_circular_2026.docx", circular_docx, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
            ),
            (200, 201),
            "POST /ingestions/upload (DOCX)",
        )
        circular_pdf = _make_pdf(
            "RBI Digital Payments Security Circular 2026",
            [
                "Circular Ref: RBI/2026-27/DPSS-14",
                "Para 4.1: Enforce real-time velocity limits on UPI merchant settlements.",
                "Para 4.2: Mandatory 2FA and device binding for mobile banking transfers.",
            ],
        )
        _check(
            await hia.post(
                "/api/v1/ingestions/upload",
                data={"framework_name": "RBI Digital Payments Security 2026"},
                files={"file": ("rbi_dpss_security_2026.pdf", circular_pdf, "application/pdf")},
            ),
            (200, 201),
            "POST /ingestions/upload (PDF)",
        )

        # 6. 9 Auditable Entities (diverse types, watchlist, breach, Day-1 unaudited)
        entities_spec = [
            ("Core Banking & IT Change Management", "IT_SYSTEM", "CBS operations & release management", "cto@xyzbank.in", True, False, True, False, False, 380),
            ("Mumbai Fort Flagship Branch", "BRANCH", "Retail deposits, gold loans & cash", "branch.fort@xyzbank.in", False, True, False, False, False, 990),   # 32.5m WATCH
            ("Delhi Connaught Place Branch", "BRANCH", "High-value retail & corporate cash", "branch.cp@xyzbank.in", True, True, False, False, False, 1140),     # 37.5m BREACH!
            ("Bengaluru Indiranagar Branch", "BRANCH", "Urban retail & MSME lending", "branch.blr@xyzbank.in", False, False, False, False, False, 240),
            ("Treasury & ALM Operations", "HO_DEPT", "SLR, money market & liquidity ops", "treasury.head@xyzbank.in", True, False, False, False, False, 330),
            ("KYC / AML Compliance Cell", "HO_DEPT", "Transaction monitoring & FIU-IND", "aml.head@xyzbank.in", False, True, False, False, False, 400),
            ("Digital UPI & Mobile Banking", "IT_SYSTEM", "UPI switch, IMPS & app backend", "digital.head@xyzbank.in", True, False, True, True, False, 190),
            ("Apex FinServe BC Partner", "OUTSOURCED_BC_VENDOR", "Micro-banking customer onboarding", "bc.ops@xyzbank.in", False, False, False, True, True, None), # DAY-1 UNAUDITED
            ("Western Region Gold Loan Hub", "REGIONAL_OFFICE", "Gold appraisal & vault oversight", "gold.hub@xyzbank.in", True, False, False, False, False, 520),
        ]
        ent_ids = {}
        for name, etype, act_desc, owner, fp, aml, cit, nbl, out_bc, days_ago in entities_spec:
            payload = {
                "entity_name": name,
                "entity_type": etype,
                "business_activity": act_desc,
                "department_head_email": owner,
                "is_fraud_prone": fp,
                "is_aml_cft": aml,
                "is_critical_it": cit,
                "is_new_business_line": nbl,
                "is_outsourced": out_bc,
                "last_closed_audit_date": (today - timedelta(days=days_ago)).isoformat() if days_ago is not None else None,
            }
            r = _check(await hia.post("/api/v1/entities", json=payload), 201, f"POST /entities ({name[:28]})")
            ent_ids[name] = r["id"]

        # 7. Methodology v1 (LOCKED) + cloned v2 (DRAFT)
        mth = _check(await hia.post("/api/v1/methodologies", json={"name": f"XYZ Bank RBIA Methodology {FY}"}), 201, "POST /methodologies")
        _check(await hia.post(f"/api/v1/methodologies/{mth['id']}/load-sfb-benchmark"), 200, "POST /methodologies/{id}/load-sfb-benchmark")
        acb_pdf = _make_pdf(
            "XYZ Small Finance Bank — ACB Resolution Minutes",
            [
                f"Resolution Ref: ACB/XYZ/{FY}/MTH-01",
                f"Date: {today.isoformat()}",
                "Approved RBIA Para 22 Methodology weights (100% Inherent / 100% Control).",
                "Signed: Chairperson, Audit Committee of the Board.",
            ],
        )
        up_mth = _check(
            await hia.post(f"/api/v1/methodologies/{mth['id']}/upload-minutes", files={"file": ("xyz_acb_minutes.pdf", acb_pdf, "application/pdf")}),
            200,
            "POST /methodologies/{id}/upload-minutes (PDF)",
        )
        _check(
            await hia.post(
                f"/api/v1/methodologies/{mth['id']}/lock",
                json={
                    "acb_resolution_date": today.isoformat(),
                    "acb_reference_number": f"ACB/XYZ/{FY}/MTH-01",
                    "acb_minutes_pdf_url": f"upload://{up_mth['safe_filename']}",
                },
            ),
            200,
            "POST /methodologies/{id}/lock",
        )
        _check(await hia.post(f"/api/v1/methodologies/{mth['id']}/clone"), 201, "POST /methodologies/{id}/clone (v2 DRAFT)")

        # 8. 7 ERAs across Risk Exposure Matrix cells + Auto-Generate Annual Audit Plan
        era_specs = [
            ("Core Banking & IT Change Management", [3, 2, 3, 2, 3, 2, 2, 2, 2]),
            ("Mumbai Fort Flagship Branch", [2, 3, 2, 2, 2, 2, 2, 2, 2]),
            ("Delhi Connaught Place Branch", [3, 3, 3, 2, 3, 3, 3, 3, 2]),
            ("Bengaluru Indiranagar Branch", [1, 1, 2, 1, 1, 1, 1, 1, 1]),
            ("Treasury & ALM Operations", [3, 2, 2, 3, 2, 2, 1, 2, 1]),
            ("KYC / AML Compliance Cell", [2, 2, 3, 2, 2, 2, 2, 1, 2]),
            ("Digital UPI & Mobile Banking", [3, 3, 3, 3, 2, 2, 2, 2, 2]),
        ]
        for ename, scores in era_specs:
            _check(
                await hia.post(
                    "/api/v1/eras",
                    json={
                        "entity_id": ent_ids[ename],
                        "methodology_id": mth["id"],
                        "financial_year": FY_LABEL,
                        "scores": [{"param_number": i + 1, "score": s, "raw_fact": f"XYZ MIS Metric #{i + 1} verified"} for i, s in enumerate(scores)],
                    },
                ),
                201,
                f"POST /eras ({ename[:26]})",
            )
        _check(await hia.post("/api/v1/planning/auto-generate-plan"), (200, 201), "POST /planning/auto-generate-plan")
        matrix_data = _check(await hia.get("/api/v1/planning/matrix"), 200, "GET /planning/matrix")
        plan_by_ent = {p["entity_id"]: p["id"] for p in matrix_data.get("plans", [])}

        # ------------------------------------------------------------------
        # AUDIT 1: FINALIZED — Core Banking & ITGC
        # ------------------------------------------------------------------
        aud1 = _check(
            await hia.post(
                "/api/v1/audits",
                json={
                    "entity_id": ent_ids["Core Banking & IT Change Management"],
                    "plan_id": plan_by_ent.get(ent_ids["Core Banking & IT Change Management"]),
                    "audit_title": f"Core Banking & ITGC Audit ({FY_LABEL})",
                    "audit_spoc_email": "spoc.it@xyzbank.in",
                    "start_date": (today - timedelta(days=30)).isoformat(),
                    "target_end_date": (today - timedelta(days=2)).isoformat(),
                },
            ),
            201,
            "POST /audits (AUD-001 Core Banking)",
        )
        sr1 = _check(
            await aud_cli.post(
                f"/api/v1/audits/{aud1['id']}/scope-risks",
                json={"risk_title": "Unauthorized production schema change", "risk_event": "Direct DDL bypassing CI/CD gate", "potential_consequence": "Data corruption or outage", "promote_to_master": True, "p1_fin": 3, "p2_reg": 3, "p3_ops": 2, "p4_rep": 2, "p5_cust": 2, "frequency": 3},
            ),
            201,
            "POST /audits/1/scope-risks",
        )
        _check(await mgr.post(f"/api/v1/audits/{aud1['id']}/scope-risks/{sr1['id']}/sign-off"), 200, "POST /audits/1/sign-off")
        ind1 = _check(
            await aud_cli.post(f"/api/v1/audits/{aud1['id']}/indents", json={"scope_risk_id": sr1["id"], "title": "Q3 Production Change Tickets", "request_description": "CSV export of approved emergency changes.", "spoc_email": "spoc.it@xyzbank.in"}),
            201,
            "POST /audits/1/indents",
        )
        ev_csv = _make_csv([["TicketID", "Approver", "Status"], ["CHG-101", "cto@xyzbank.in", "APPROVED"], ["CHG-102", "ciso@xyzbank.in", "APPROVED"]])
        _check(await aud_cli.post(f"/api/v1/audits/{aud1['id']}/indents/{ind1['id']}/evidence", files={"file": ("prod_changes_q3.csv", ev_csv, "text/csv")}), 200, "POST /audits/1/indents/evidence (CSV)")
        c1 = _check(await aud_cli.post(f"/api/v1/audits/{aud1['id']}/checklists", json={"scope_risk_id": sr1["id"], "indent_id": ind1["id"], "step_title": "Check dual approval on emergency releases", "test_type": "TOE"}), 201, "POST /audits/1/chk1")
        _check(await aud_cli.patch(f"/api/v1/audits/{aud1['id']}/checklists/{c1['id']}", json={"population_size": 20, "sample_size": 10, "exceptions_count": 0, "result": "PASS", "notes": "All 10 approved."}), 200, "PATCH /audits/1/chk1 PASS")
        c2 = _check(await aud_cli.post(f"/api/v1/audits/{aud1['id']}/checklists", json={"scope_risk_id": sr1["id"], "step_title": "Verify direct DB access disabled for devs", "test_type": "SUBSTANTIVE"}), 201, "POST /audits/1/chk2")
        _check(await aud_cli.patch(f"/api/v1/audits/{aud1['id']}/checklists/{c2['id']}", json={"population_size": 15, "sample_size": 15, "exceptions_count": 2, "result": "FAIL", "notes": "2 stale admin accounts."}), 200, "PATCH /audits/1/chk2 FAIL")
        n1 = _check(await mgr.post(f"/api/v1/audits/{aud1['id']}/review-notes", json={"target_module": "AUD", "target_id": aud1["display_id"], "note_text": "Document root cause for 2 stale admin IDs."}), (200, 201), "POST /audits/1/review-notes")
        _check(await mgr.patch(f"/api/v1/review-notes/{n1['id']}/resolve"), 200, "PATCH /review-notes/resolve")
        _check(await aud_cli.post(f"/api/v1/audits/{aud1['id']}/timesheets", json={"work_date": (today - timedelta(days=5)).isoformat(), "man_days": "1.50"}), (200, 201), "POST /audits/1/timesheets")

        obs1 = _check(
            await mgr.post(
                "/api/v1/observations",
                json={"audit_id": aud1["id"], "scope_risk_id": sr1["id"], "title": "Stale Privileged Accounts Active in CBS", "criteria_condition": "2 separated contractor IDs retained DB write privileges after exit.", "recommendation": "Automate IAM de-provisioning tied to HRMS exit triggers.", "severity": "H", "is_repeat_finding": False, "observation_owner_email": "cto@xyzbank.in", "raising_workpaper_url": "upload://verified_placeholder.pdf"},
            ),
            201,
            "POST /observations (AUD-001 H)",
        )
        wp_pdf = _make_pdf("Raising Workpaper — Stale Privileged Accounts", ["Verified IAM extract against HRMS exit roster."])
        _check(await mgr.post(f"/api/v1/observations/{obs1['id']}/raising-workpaper", files={"file": ("obs_raising_wp.pdf", wp_pdf, "application/pdf")}), 200, "POST /obs1/raising-workpaper")
        act1 = _check(await mgr.post(f"/api/v1/observations/{obs1['id']}/actions", json={"action_description": "Revoke both stale IDs and deploy automated HRMS-IAM sync.", "action_owner_email": "ciso@xyzbank.in", "department": "IT Security", "target_date": (today + timedelta(days=30)).isoformat()}), 201, "POST /obs1/actions")
        rca1 = _check(await mgr.post(f"/api/v1/observations/{obs1['id']}/rcas", json={"category": "SYSTEM_IT", "why_summary": "No automated webhook between HRMS exits and CBS IAM."}), 201, "POST /obs1/rcas")
        _check(await mgr.post(f"/api/v1/rcas/{rca1['id']}/promote-cau"), 200, "POST /rca1/promote-cau")

        # ------------------------------------------------------------------
        # AUDIT 2: ACTIVE FIELDWORK — Mumbai Fort Flagship Branch
        # ------------------------------------------------------------------
        aud2 = _check(
            await hia.post(
                "/api/v1/audits",
                json={
                    "entity_id": ent_ids["Mumbai Fort Flagship Branch"],
                    "plan_id": plan_by_ent.get(ent_ids["Mumbai Fort Flagship Branch"]),
                    "audit_title": f"Mumbai Fort Cash, Vault & KYC Audit ({FY_LABEL})",
                    "audit_spoc_email": "branch.fort@xyzbank.in",
                    "start_date": (today - timedelta(days=10)).isoformat(),
                    "target_end_date": (today + timedelta(days=20)).isoformat(),
                },
            ),
            201,
            "POST /audits (AUD-002 Mumbai Fort)",
        )
        sr2a = _check(await aud_cli.post(f"/api/v1/audits/{aud2['id']}/scope-risks", json={"risk_title": "Vault dual-custody lapse during peak hours", "p1_fin": 3, "p2_reg": 2, "p3_ops": 3, "p4_rep": 2, "p5_cust": 2, "frequency": 2}), 201, "POST /audits/2/sr2a")
        _check(await aud_cli.post(f"/api/v1/audits/{aud2['id']}/scope-risks", json={"risk_title": "Incomplete CKYC OVD upload on savings accounts", "p1_fin": 1, "p2_reg": 3, "p3_ops": 2, "p4_rep": 2, "p5_cust": 2, "frequency": 3}), 201, "POST /audits/2/sr2b")
        _check(await aud_cli.post(f"/api/v1/audits/{aud2['id']}/scope-risks", json={"risk_title": "Stationery register numbering gap", "p1_fin": 1, "p2_reg": 1, "p3_ops": 1, "p4_rep": 1, "p5_cust": 1, "frequency": 2}), 201, "POST /audits/2/sr2c (S-zone)")
        _check(await mgr.post(f"/api/v1/audits/{aud2['id']}/scope-risks/{sr2a['id']}/sign-off"), 200, "POST /audits/2/sign-off")
        ind2a = _check(await aud_cli.post(f"/api/v1/audits/{aud2['id']}/indents", json={"scope_risk_id": sr2a["id"], "title": "Dual-Custody Vault Register Scan", "request_description": "Last 30 days signed vault entry log.", "spoc_email": "branch.fort@xyzbank.in"}), 201, "POST /audits/2/ind2a")
        _check(await aud_cli.post(f"/api/v1/audits/{aud2['id']}/indents", json={"title": "High-Value Cash Deposit Register", "request_description": "CTR threshold register >= INR 10L.", "spoc_email": "branch.fort@xyzbank.in"}), 201, "POST /audits/2/ind2b")
        c2a = _check(await aud_cli.post(f"/api/v1/audits/{aud2['id']}/checklists", json={"scope_risk_id": sr2a["id"], "indent_id": ind2a["id"], "step_title": "Re-perform physical gold & cash count", "test_type": "SUBSTANTIVE"}), 201, "POST /audits/2/chk1")
        _check(await aud_cli.patch(f"/api/v1/audits/{aud2['id']}/checklists/{c2a['id']}", json={"population_size": 10, "sample_size": 10, "exceptions_count": 0, "result": "PASS", "notes": "Vault tallied."}), 200, "PATCH /audits/2/chk1 PASS")
        c2b = _check(await aud_cli.post(f"/api/v1/audits/{aud2['id']}/checklists", json={"step_title": "Sample 25 new savings accounts for CKYC", "test_type": "TOE"}), 201, "POST /audits/2/chk2")
        _check(await aud_cli.patch(f"/api/v1/audits/{aud2['id']}/checklists/{c2b['id']}", json={"population_size": 120, "sample_size": 25, "exceptions_count": 4, "result": "FAIL", "notes": "4 missing address proofs."}), 200, "PATCH /audits/2/chk2 FAIL")
        _check(await aud_cli.post(f"/api/v1/audits/{aud2['id']}/checklists", json={"step_title": "Verify CCTV retention >= 90 days", "test_type": "TOD"}), 201, "POST /audits/2/chk3 (PENDING)")
        _check(await mgr.post(f"/api/v1/audits/{aud2['id']}/review-notes", json={"target_module": "AUD", "target_id": aud2["display_id"], "note_text": "Attach photos of cash counting sheet before drafting report."}), (200, 201), "POST /audits/2/open review note")
        _check(await aud_cli.post(f"/api/v1/audits/{aud2['id']}/timesheets", json={"work_date": today.isoformat(), "man_days": "1.00"}), (200, 201), "POST /audits/2/ts1")
        _check(await aud_cli.post(f"/api/v1/audits/{aud2['id']}/timesheets", json={"work_date": (today - timedelta(days=1)).isoformat(), "man_days": "0.75"}), (200, 201), "POST /audits/2/ts2")

        obs2 = _check(
            await mgr.post("/api/v1/observations", json={"audit_id": aud2["id"], "scope_risk_id": sr2a["id"], "title": "Repeat: 4 Accounts Opened Without Complete CKYC", "criteria_condition": "Address proof missing beyond T+15 days on 4 sampled accounts.", "recommendation": "Block debit freeze override without Regional Head approval.", "severity": "H", "is_repeat_finding": True, "observation_owner_email": "branch.fort@xyzbank.in", "raising_workpaper_url": "upload://kyc_sample_wp.pdf"}),
            201,
            "POST /observations (AUD-002 Repeat H)",
        )
        act2 = _check(await mgr.post(f"/api/v1/observations/{obs2['id']}/actions", json={"action_description": "Collect missing OVD proofs and apply temporary debit freeze.", "action_owner_email": "branch.fort@xyzbank.in", "department": "Retail Banking", "target_date": (today - timedelta(days=12)).isoformat()}), 201, "POST /obs2/actions (OVERDUE)")
        _check(await mgr.post(f"/api/v1/observations/{obs2['id']}/rcas", json={"category": "PEOPLE", "why_summary": "Relationship officers bypassed CKYC checklist during quarter-end push."}), 201, "POST /obs2/rcas")
        _check(await mgr.post(f"/api/v1/observations/{obs2['id']}/actions", json={"action_description": "Conduct mandatory AML refresher training for branch staff.", "action_owner_email": "aml.head@xyzbank.in", "department": "Compliance", "target_date": (today + timedelta(days=25)).isoformat()}), 201, "POST /obs2/actions (2)")
        obs3 = _check(
            await mgr.post("/api/v1/observations", json={"audit_id": aud2["id"], "title": "Cheque Book Stationery Log Not Signed Weekly", "criteria_condition": "2 weekly sign-offs missed by branch operations officer.", "recommendation": "Enforce weekly register verification by Branch Manager.", "severity": "L", "is_repeat_finding": False, "observation_owner_email": "branch.fort@xyzbank.in", "raising_workpaper_url": "upload://stationery_log_wp.pdf"}),
            201,
            "POST /observations (AUD-002 L)",
        )
        _check(await mgr.post(f"/api/v1/observations/{obs3['id']}/actions", json={"action_description": "Complete weekly dual sign-off on stationery register.", "action_owner_email": "branch.fort@xyzbank.in", "department": "Branch Ops", "target_date": (today + timedelta(days=45)).isoformat()}), 201, "POST /obs3/actions")

        # ------------------------------------------------------------------
        # AUDIT 3: SCOPING — Treasury & ALM Operations (+ Pending Extension Request)
        # ------------------------------------------------------------------
        aud3 = _check(
            await hia.post(
                "/api/v1/audits",
                json={
                    "entity_id": ent_ids["Treasury & ALM Operations"],
                    "plan_id": plan_by_ent.get(ent_ids["Treasury & ALM Operations"]),
                    "audit_title": f"Treasury & ALM VaR Limit Audit ({FY_LABEL})",
                    "audit_spoc_email": "treasury.head@xyzbank.in",
                    "start_date": today.isoformat(),
                    "target_end_date": (today + timedelta(days=40)).isoformat(),
                },
            ),
            201,
            "POST /audits (AUD-003 Treasury)",
        )
        _check(await aud_cli.post(f"/api/v1/audits/{aud3['id']}/scope-risks", json={"risk_title": "Intraday stop-loss breach reported late to ALCO", "p1_fin": 3, "p2_reg": 2, "p3_ops": 2, "p4_rep": 3, "p5_cust": 1, "frequency": 2}), 201, "POST /audits/3/sr (pending sign-off)")
        obs4 = _check(
            await mgr.post("/api/v1/observations", json={"audit_id": aud3["id"], "title": "Delayed Treasury Exception Escalation", "criteria_condition": "1 intraday VaR breach escalated after 26 hours instead of 4 hours.", "recommendation": "Automate real-time email/SMS alerts to CRO and ALCO.", "severity": "M", "is_repeat_finding": False, "observation_owner_email": "treasury.head@xyzbank.in", "raising_workpaper_url": "upload://treasury_var_wp.pdf"}),
            201,
            "POST /observations (AUD-003 M)",
        )
        act4 = _check(await mgr.post(f"/api/v1/observations/{obs4['id']}/actions", json={"action_description": "Deploy automated Treasury VaR breach alert to ALCO.", "action_owner_email": "treasury.head@xyzbank.in", "department": "Treasury", "target_date": (today + timedelta(days=15)).isoformat()}), 201, "POST /obs4/actions")
        _check(await aud_cli.post(f"/api/v1/actions/{act4['id']}/request-extension", json={"new_target_date": (today + timedelta(days=45)).isoformat(), "justification": "Vendor patch for VaR module scheduled next month."}), (200, 201), "POST /actions/request-extension (pending Maker-Checker)")

        # 9. v2.1 Zero-Stall, KNF, BLK & 3 KRA Scorecards (Green, Amber, Orange)
        knf1 = _check(await hia.post("/api/v1/v21/kickoff", json={"audit_id": aud1["id"], "dept_head_email": "cto@xyzbank.in"}), (200, 201), "POST /v21/kickoff (1)")
        _check(await hia.post(f"/api/v1/v21/kickoff/{knf1['id']}/respond", json={"primary_spoc_email": "spoc.it@xyzbank.in"}), 200, "POST /v21/kickoff/respond")
        _check(await hia.post("/api/v1/v21/kickoff", json={"audit_id": aud3["id"], "dept_head_email": "treasury.head@xyzbank.in"}), (200, 201), "POST /v21/kickoff (2 pending)")

        blk1 = _check(await hia.post("/api/v1/v21/blockers", json={"target_module": "ACT", "target_record_id": act1["display_id"], "blocking_dept_head_email": "hr.head@xyzbank.in", "reason": "Waiting on HRMS API sandbox credentials for automated exit sync."}), (200, 201), "POST /v21/blockers (1)")
        _check(await mgr.post(f"/api/v1/v21/blockers/{blk1['id']}/verify", params={"approve": True}), 200, "POST /v21/blockers/verify")
        _check(await hia.post("/api/v1/v21/blockers", json={"target_module": "ACT", "target_record_id": act2["display_id"], "blocking_dept_head_email": "aml.head@xyzbank.in", "reason": "Awaiting CKYC portal downtime window resolution."}), (200, 201), "POST /v21/blockers (2 pending)")

        for owner, role_b, tat, dg in [
            ("cto@xyzbank.in", "DEPT_HEAD", "2.50", "5.00"),          # 92.50 GREEN
            ("branch.fort@xyzbank.in", "DEPT_HEAD", "12.00", "8.00"), # 80.00 AMBER
            ("aml.head@xyzbank.in", "CONTROL_OWNER", "18.00", "15.00"), # 67.00 ORANGE
        ]:
            _check(
                await hia.post("/api/v1/v21/kra/compute", json={"financial_year": FY_LABEL, "quarter": "Q1", "owner_email": owner, "role_bucket": role_b, "tat_delay_deduction": tat, "design_gap_deduction": dg}),
                (200, 201),
                f"POST /v21/kra/compute ({owner})",
            )
        _check(await hia.post("/api/v1/v21/zero-stall/run"), 200, "POST /v21/zero-stall/run")

        # 10. Dashboard Layouts (D1 personal + official lock, D3 personal)
        d1_layout = {"layout_json": [{"i": "kpi_open", "x": 0, "y": 0, "w": 6, "h": 2}, {"i": "aging", "x": 6, "y": 0, "w": 6, "h": 4}]}
        _check(await hia.put("/api/v1/governance/layout/D1", json=d1_layout), 200, "PUT /governance/layout/D1")
        _check(await hia.post("/api/v1/governance/layout/D1/lock-official", json=d1_layout), 200, "POST /governance/layout/D1/lock-official")
        _check(await hia.put("/api/v1/governance/layout/D3", json={"layout_json": [{"i": "matrix", "x": 0, "y": 0, "w": 12, "h": 4}]}), 200, "PUT /governance/layout/D3")

        # 11. Dispatch real Magic Links into Mailpit (when SMTP is configured)
        if settings.smtp_host:
            _check(await hia.post(f"/api/v1/automation/audits/{aud2['id']}/bulk-dispatch-indents"), 200, "POST /automation/audits/2/bulk-dispatch-indents -> Mailpit")
            for email, _, _, _, _, is_active, _ in USERS:
                if is_active:
                    try:
                        r = await hia.post("/api/v1/auth/request-otp", json={"email": email})
                        if r.status_code == 200:
                            print(f"  [HTTP 200] OTP email dispatched -> {email} (Mailpit)")
                    except Exception:
                        pass

        # 12. Finalize AUD-001
        fin = _check(await hia.post(f"/api/v1/audits/{aud1['id']}/finalize"), 200, "POST /audits/1/finalize")
        print(f"  -> Finalized Audit {aud1['display_id']}: score={fin['control_health_score']}, rating={fin['report_rating']}")

        # 13. Verify & save all binary/text exports + fixtures
        docx_bytes = _check(await hia.get(f"/api/v1/audits/{aud1['id']}/report/docx"), 200, "GET /audits/1/report/docx")
        assert isinstance(docx_bytes, bytes) and docx_bytes[:2] == b"PK" and len(docx_bytes) > 1000
        (out_dir / "xyz_audit_report.docx").write_bytes(docx_bytes)

        pptx_bytes = _check(await hia.get(f"/api/v1/audits/{aud1['id']}/report/pptx"), 200, "GET /audits/1/report/pptx")
        assert isinstance(pptx_bytes, bytes) and pptx_bytes[:2] == b"PK" and len(pptx_bytes) > 1000
        (out_dir / "xyz_audit_report.pptx").write_bytes(pptx_bytes)

        pdf_bytes = _check(await hia.get(f"/api/v1/audits/{aud1['id']}/report/pdf"), 200, "GET /audits/1/report/pdf")
        assert isinstance(pdf_bytes, bytes) and pdf_bytes.startswith(b"%PDF") and len(pdf_bytes) > 500
        (out_dir / "xyz_audit_report.pdf").write_bytes(pdf_bytes)

        gov_pptx = _check(await hia.get("/api/v1/governance/export/pptx"), 200, "GET /governance/export/pptx")
        assert isinstance(gov_pptx, bytes) and gov_pptx[:2] == b"PK" and len(gov_pptx) > 1000
        (out_dir / "xyz_acb_board_pack.pptx").write_bytes(gov_pptx)

        gov_pdf = _check(await hia.get("/api/v1/governance/export/pdf"), 200, "GET /governance/export/pdf")
        assert isinstance(gov_pdf, bytes) and gov_pdf.startswith(b"%PDF") and len(gov_pdf) > 500
        (out_dir / "xyz_acb_board_pack.pdf").write_bytes(gov_pdf)

        csv_bytes = _check(await hia.get("/api/v1/logs/export.csv"), 200, "GET /logs/export.csv")
        assert isinstance(csv_bytes, bytes) and b"display_id" in csv_bytes
        (out_dir / "xyz_audit_logs.csv").write_bytes(csv_bytes)

        zip_bytes = _check(await hia.post("/api/v1/admin/full-bank-export"), 200, "POST /admin/full-bank-export (ZIP)")
        assert isinstance(zip_bytes, bytes) and zip_bytes[:2] == b"PK"
        with zipfile.ZipFile(io.BytesIO(zip_bytes)) as zf:
            assert "manifest.json" in zf.namelist()
        (out_dir / "xyz_full_bank_export.zip").write_bytes(zip_bytes)

        search_res = _check(await hia.get("/api/v1/search", params={"q": "HRMS"}), 200, "GET /search?q=HRMS")
        assert len(search_res.get("results", [])) >= 1

        (out_dir / "fixture_acb_minutes.pdf").write_bytes(acb_pdf)
        (out_dir / "fixture_rbi_circular.docx").write_bytes(circular_docx)
        (out_dir / "fixture_rbi_dpss_security.pdf").write_bytes(circular_pdf)
        (out_dir / "fixture_prod_changes_q3.csv").write_bytes(ev_csv)
        (out_dir / "fixture_obs_raising_wp.pdf").write_bytes(wp_pdf)
        (out_dir / "fixture_sample.pptx").write_bytes(_make_pptx("XYZ Bank Sample Fixture", ["Generated with python-pptx", "SHA-256 verified"]))

        guide_lines = [
            "# XYZ Small Finance Bank — Complete Seeded Scenario & Login Guide",
            "",
            f"- **Bank Domain:** `@{DOMAIN}`",
            f"- **Financial Year:** `{FY_LABEL}`",
            "- **Frontend:** `http://localhost:3000`",
            "- **Backend Readiness:** `http://localhost:8000/readyz`",
            "- **Fake SMTP Inbox (Mailpit):** `http://localhost:8025` (Docker) or terminal output (Native `ops/dev_smtp_catcher.py`)",
            "- **Auth Model:** Passwordless 6-digit Email OTP (zero passwords stored).",
            "",
            "## Tier 1 Portal Users",
            "| Email | Name | Role | Department | Audit Function? | Active? |",
            "|---|---|---|---|---|---|",
        ]
        for email, full_name, role, dept, is_audit, is_active, _ in USERS:
            guide_lines.append(f"| `{email}` | {full_name} | `{role}` | {dept} | `{is_audit}` | `{is_active}` |")
        guide_lines.extend([
            "",
            "## Seeded Bank Scenarios",
            "- **9 Entities:** IT Systems, Mumbai Fort (36m Watchlist), Delhi CP (36m Breach), Bengaluru, Treasury, KYC/AML, Digital UPI, Apex FinServe BC (Day-1 Unaudited), Gold Loan Hub",
            "- **2 Methodologies:** v1 `ACB_APPROVED_LOCKED` (PDF + SHA-256) + v2 `DRAFT` clone",
            "- **7 ERAs & 7 Plans:** Spanning Cells A–I across the 3x3 Risk Exposure Matrix",
            "- **3 Audits:**",
            f"  - `{aud1['display_id']}` — **FINALIZED** Core Banking & ITGC (Score `{fin['control_health_score']}`, Rating `{fin['report_rating']}`)",
            f"  - `{aud2['display_id']}` — **FIELDWORK** Mumbai Fort Branch (Repeat High OBS, overdue ACT, open IND Magic Links sent to Mailpit, open review note)",
            f"  - `{aud3['display_id']}` — **SCOPING** Treasury & ALM (pending P1 sign-off, pending Maker-Checker due-date extension)",
            "- **v2.1 Governance:** 2 KNF nominations, 2 BLK blocker-shifts, 3 KRA scorecards (`GREEN_ON_TRACK`, `AMBER_WATCH`, `ORANGE_CONSEQUENCE`)",
            "- **Universes & Ingestion:** 5 CAUs, 6 RSKs, 6 CTRs, 4 STDs, 4 CSMs, 2 INGs (DOCX + PDF with extracted clauses), 3 Custom Fields",
            "",
        ])
        (out_dir / "XYZ_BANK_LOGINS_AND_GUIDE.md").write_text("\n".join(guide_lines), encoding="utf-8")

        print(
            f"[OK] Rich XYZ Bank seed & exports complete in {out_dir}: "
            f"DOCX={len(docx_bytes)}B, PPTX={len(pptx_bytes)}B, PDF={len(pdf_bytes)}B, "
            f"GovPPTX={len(gov_pptx)}B, GovPDF={len(gov_pdf)}B, CSV={len(csv_bytes)}B, "
            f"ZIP={len(zip_bytes)}B (sha256={hashlib.sha256(zip_bytes).hexdigest()[:12]})."
        )


def main() -> None:
    parser = argparse.ArgumentParser(description="Rich XYZ Bank clean-slate seeder & export verifier.")
    parser.add_argument("--api-url", default=os.getenv("PRAMAAN_API_URL", "http://127.0.0.1:8000"))
    parser.add_argument("--upload-dir", default=os.getenv("UPLOAD_DIR", "/app/uploads"))
    parser.add_argument("--export-dir", default="/tmp/pramaan_xyz_exports")
    parser.add_argument("--reset", action="store_true")
    parser.add_argument("--reset-audit-logs", action="store_true")
    parser.add_argument("--seed", action="store_true")
    args = parser.parse_args()

    if not args.reset and not args.seed:
        parser.error("Specify --reset and/or --seed.")

    async def _run() -> None:
        if args.reset:
            await reset_database(reset_audit_logs=args.reset_audit_logs, upload_dir=Path(args.upload_dir))
        if args.seed:
            await run_api_seed_and_verify(args.api_url, Path(args.export_dir))

    with open("/tmp/pramaan_seed_xyz_bank.lock", "w", encoding="utf-8") as lock_file:
        fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX)
        try:
            asyncio.run(_run())
        finally:
            fcntl.flock(lock_file.fileno(), fcntl.LOCK_UN)


if __name__ == "__main__":
    main()
