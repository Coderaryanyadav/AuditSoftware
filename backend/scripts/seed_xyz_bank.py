"""Idempotent, API-first clean-slate seeder & binary export verifier for XYZ Bank (xyzbank.in).

IMPORTANT:
- Kept completely separate from `backend/app/cli.py` (Day-1 zero-demo-data bootstrap).
- Does NOT weaken WORM triggers or schema invariants.
- For `--reset`, uses the privileged DB connection (`DATABASE_URL` / migrator role) to
  archive/truncate application tables, reset `id_sequences`, and clean `UPLOAD_DIR`.
  On `audit_logs`, WORM `BEFORE TRUNCATE` triggers are respected by default; pass
  `--reset-audit-logs` explicitly only in disposable non-production test environments
  running under the table-owner/migrator role (it temporarily drops & immediately
  re-enables the partition trigger inside a single transaction—never in app code).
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
from datetime import date, timedelta
from pathlib import Path

import httpx
from docx import Document
from pptx import Presentation
from reportlab.pdfgen import canvas
from sqlalchemy import select, text

# Ensure `/app` is importable when executed as `python scripts/seed_xyz_bank.py`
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
    ("hia@xyzbank.in", "Arundhati Rao", "HIA_CAE", "Internal Audit", True),
    ("manager@xyzbank.in", "Vikram Menon", "Audit_Manager", "Internal Audit", True),
    ("auditor@xyzbank.in", "Neha Kulkarni", "Auditor", "Internal Audit", True),
    ("acb.board@xyzbank.in", "Rajeshwari Iyer", "ACB_Board_ReadOnly", "Audit Committee of Board", True),
    ("sysadmin@xyzbank.in", "Karthik Nair", "Sys_Admin", "IT Infrastructure", False),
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
    """Truncate application tables in FK-safe order and clean UPLOAD_DIR."""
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
                await session.execute(
                    text("SELECT tablename FROM pg_tables WHERE schemaname = 'public'")
                )
            ).fetchall()
        }
        to_truncate = [t for t in app_tables if t in existing]
        if to_truncate:
            await session.execute(
                text(f"TRUNCATE TABLE {', '.join(to_truncate)} RESTART IDENTITY CASCADE;")
            )

        if reset_audit_logs:
            # Disposable non-production reset ONLY (uses table-owner/migrator privileges).
            print("[WARN] --reset-audit-logs enabled: truncating audit_logs partitions via migrator role.")
            await session.execute(text("ALTER TABLE audit_logs DISABLE TRIGGER trg_audit_logs_no_truncate;"))
            await session.execute(text("TRUNCATE TABLE audit_logs;"))
            await session.execute(text("ALTER TABLE audit_logs ENABLE TRIGGER trg_audit_logs_no_truncate;"))

        year = utc_now().year
        await session.execute(
            text("UPDATE id_sequences SET last_val = 0 WHERE year = :yr"),
            {"yr": year},
        )
        await session.commit()

    if upload_dir.exists():
        for child in upload_dir.iterdir():
            if child.is_dir():
                shutil.rmtree(child)
            else:
                child.unlink()
    upload_dir.mkdir(parents=True, exist_ok=True)
    print(f"[OK] Reset complete: truncated {len(to_truncate)} tables, zeroed id_sequences ({utc_now().year}), cleaned {upload_dir}.")


async def bootstrap_users_and_sessions() -> dict[str, str]:
    """Seed domain whitelist + Tier 1 users and mint short-lived portal cookies (zero passwords)."""
    settings = get_settings()
    tokens: dict[str, str] = {}
    now = utc_now()
    async with AsyncSessionLocal() as session:
        dom = (
            await session.execute(select(DomainWhitelist).where(DomainWhitelist.domain == DOMAIN))
        ).scalar_one_or_none()
        if not dom:
            session.add(
                DomainWhitelist(
                    domain=DOMAIN,
                    is_external_vendor_override=False,
                    updated_by_email="hia@xyzbank.in",
                )
            )
            await session.flush()

        for email, full_name, role, dept, is_audit in USERS:
            user = (await session.execute(select(User).where(User.email == email))).scalar_one_or_none()
            if not user:
                did = await generate_display_id(session, "USR", year=now.year)
                user = User(
                    display_id=did,
                    email=email,
                    full_name=full_name,
                    role=role,
                    department=dept,
                    is_audit_function=is_audit,
                    audit_tenure_start_date=ist_today() - timedelta(days=400 if is_audit else 120),
                    is_active=True,
                )
                session.add(user)
                await session.flush()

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
    print(f"[OK] Bootstrapped @{DOMAIN} + {len(USERS)} users and minted API session cookies ({settings.session_cookie_name}).")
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

    hia_headers = {"Origin": settings.frontend_origin.rstrip("/")}

    def client_for(role: str) -> httpx.AsyncClient:
        return httpx.AsyncClient(
            base_url=base_url.rstrip("/"),
            cookies={cookie_name: tokens[role]},
            headers=hia_headers,
            timeout=30.0,
        )

    async with client_for("HIA_CAE") as hia, client_for("Audit_Manager") as mgr, client_for("Auditor") as aud_cli:
        # 1. Bank Policy Config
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

        # 2. Master Universes (CAU -> RSK -> CTR -> IND/CHK templates) + Crosswalk (STD, CSM)
        cau = _check(
            await hia.post(
                "/api/v1/universes/causes",
                json={"title": "Unpatched Core Banking Middleware", "category": "SYSTEM_IT"},
            ),
            201,
            "POST /universes/causes",
        )
        rsk = _check(
            await hia.post(
                "/api/v1/universes/risks",
                json={
                    "cause_id": cau["id"],
                    "risk_event": "Privileged access misuse in CBS",
                    "potential_consequence": "Unauthorized fund transfers and regulatory penalties",
                },
            ),
            201,
            "POST /universes/risks",
        )
        ctr = _check(
            await hia.post(
                "/api/v1/universes/controls",
                json={
                    "risk_id": rsk["id"],
                    "control_title": "Maker-Checker Privileged Access Review",
                    "control_description": "Quarterly reconciliation of CBS admin roles against HR directory.",
                    "control_type": "DETECTIVE",
                    "automation_level": "SEMI_AUTOMATED",
                    "default_control_owner_email": "ciso@xyzbank.in",
                },
            ),
            201,
            "POST /universes/controls",
        )
        _check(
            await hia.post(
                "/api/v1/universes/indents",
                json={
                    "control_id": ctr["id"],
                    "title": "CBS Admin Role Extract",
                    "request_description": "Provide signed quarterly privileged user dump.",
                },
            ),
            201,
            "POST /universes/indents",
        )
        _check(
            await hia.post(
                "/api/v1/universes/checklists",
                json={
                    "control_id": ctr["id"],
                    "step_title": "Verify maker-checker sign-off on all elevated roles",
                    "test_procedure": "Compare privileged IDs against approved change tickets.",
                    "test_type": "TOE",
                },
            ),
            201,
            "POST /universes/checklists",
        )
        std = _check(
            await hia.post(
                "/api/v1/crosswalk/clauses",
                json={
                    "framework_name": "RBI Master Direction - IT Governance",
                    "version": "2026",
                    "clause_number": "Para 14(2)",
                    "clause_title": "Privileged Access Management",
                    "requirement_text": "All privileged access to critical IT systems must follow least privilege and periodic review.",
                },
            ),
            201,
            "POST /crosswalk/clauses",
        )
        _check(
            await hia.post(
                "/api/v1/crosswalk/mappings",
                json={"control_id": ctr["id"], "standard_clause_id": std["id"]},
            ),
            201,
            "POST /crosswalk/mappings",
        )

        # 3. Regulatory Ingestion upload (real DOCX circular)
        circular_docx = _make_docx(
            "XYZ Bank — RBI Circular Intake (Test Fixture)",
            [
                "Circular Ref: RBI/2026-27/IT-09",
                "Clause 1.1: Critical IT vendors must undergo annual SOC 2 Type II or IS audit.",
                "Clause 1.2: Dual control required for all privileged database schema changes.",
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

        # 4. Entities (IT System, Branch, Day-1 Unaudited BC Vendor, 36m Watchlist Branch)
        today = ist_today()
        ent_it = _check(
            await hia.post(
                "/api/v1/entities",
                json={
                    "entity_name": "Core Banking & IT Change Management",
                    "entity_type": "IT_SYSTEM",
                    "business_activity": "CBS operations, middleware, and release management",
                    "department_head_email": "cto@xyzbank.in",
                    "is_critical_it": True,
                    "is_fraud_prone": True,
                    "last_closed_audit_date": (today - timedelta(days=380)).isoformat(),
                },
            ),
            201,
            "POST /entities (IT System)",
        )
        ent_branch = _check(
            await hia.post(
                "/api/v1/entities",
                json={
                    "entity_name": "Mumbai Fort Flagship Branch",
                    "entity_type": "BRANCH",
                    "business_activity": "Retail deposits, gold loans, and cash operations",
                    "department_head_email": "branch.fort@xyzbank.in",
                    "is_aml_cft": True,
                    "last_closed_audit_date": (today - timedelta(days=990)).isoformat(),
                },
            ),
            201,
            "POST /entities (36m Watchlist Branch)",
        )
        _check(
            await hia.post(
                "/api/v1/entities",
                json={
                    "entity_name": "Apex FinServe BC Partner",
                    "entity_type": "OUTSOURCED_BC_VENDOR",
                    "business_activity": "Outsourced micro-banking customer onboarding",
                    "department_head_email": "bc.ops@xyzbank.in",
                    "is_outsourced": True,
                    "is_new_business_line": True,
                    "last_closed_audit_date": None,
                },
            ),
            201,
            "POST /entities (Day-1 Unaudited BC Vendor)",
        )

        # 5. Methodology -> Load SFB Benchmark -> Upload real PDF ACB Minutes -> Lock
        mth = _check(
            await hia.post("/api/v1/methodologies", json={"name": f"XYZ Bank RBIA Methodology {FY}"}),
            201,
            "POST /methodologies",
        )
        _check(
            await hia.post(f"/api/v1/methodologies/{mth['id']}/load-sfb-benchmark"),
            200,
            "POST /methodologies/{id}/load-sfb-benchmark",
        )
        acb_pdf = _make_pdf(
            "XYZ Small Finance Bank — ACB Resolution Minutes",
            [
                f"Resolution Reference: ACB/XYZ/{FY}/MTH-01",
                f"Date: {today.isoformat()}",
                "Approved RBIA Para 22 Methodology weights (100% Inherent / 100% Control).",
                "Signed: Chairperson, Audit Committee of the Board.",
            ],
        )
        up_mth = _check(
            await hia.post(
                f"/api/v1/methodologies/{mth['id']}/upload-minutes",
                files={"file": ("xyz_acb_minutes.pdf", acb_pdf, "application/pdf")},
            ),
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

        # 6. ERAs + Auto-Generate Annual Audit Plan
        for ent_id, base_scores in [(ent_it["id"], [3, 2, 3, 2, 3, 2, 2, 2, 2]), (ent_branch["id"], [2, 2, 2, 2, 1, 2, 1, 2, 1])]:
            _check(
                await hia.post(
                    "/api/v1/eras",
                    json={
                        "entity_id": ent_id,
                        "methodology_id": mth["id"],
                        "financial_year": FY_LABEL,
                        "scores": [{"param_number": i + 1, "score": s, "raw_fact": f"Verified MIS metric #{i + 1}"} for i, s in enumerate(base_scores)],
                    },
                ),
                201,
                f"POST /eras (entity={ent_id})",
            )
        _check(await hia.post("/api/v1/planning/auto-generate-plan"), (200, 201), "POST /planning/auto-generate-plan")
        matrix_data = _check(await hia.get("/api/v1/planning/matrix"), 200, "GET /planning/matrix")
        plan_id = matrix_data["plans"][0]["id"] if matrix_data.get("plans") else None

        # 7. Launch Audit -> Scope Risks (P1) -> Sign-Off -> IND + Real Uploads -> CHK Execution
        aud = _check(
            await hia.post(
                "/api/v1/audits",
                json={
                    "entity_id": ent_it["id"],
                    "plan_id": plan_id,
                    "audit_title": f"XYZ Bank Core Banking & ITGC Audit ({FY_LABEL})",
                    "audit_spoc_email": "spoc.it@xyzbank.in",
                    "start_date": (today - timedelta(days=15)).isoformat(),
                    "target_end_date": (today + timedelta(days=15)).isoformat(),
                },
            ),
            201,
            "POST /audits",
        )
        audit_id = aud["id"]

        sr = _check(
            await aud_cli.post(
                f"/api/v1/audits/{audit_id}/scope-risks",
                json={
                    "risk_title": "Unauthorized production schema change",
                    "risk_event": "Direct DDL execution bypassing CI/CD gate",
                    "potential_consequence": "Data corruption or regulatory reporting outage",
                    "promote_to_master": True,
                    "p1_fin": 3,
                    "p2_reg": 3,
                    "p3_ops": 2,
                    "p4_rep": 2,
                    "p5_cust": 2,
                    "frequency": 3,
                },
            ),
            201,
            "POST /audits/{id}/scope-risks",
        )
        _check(
            await mgr.post(f"/api/v1/audits/{audit_id}/scope-risks/{sr['id']}/sign-off"),
            200,
            "POST /audits/{id}/scope-risks/{sr}/sign-off",
        )

        # Raise IND and upload real CSV evidence
        ind = _check(
            await aud_cli.post(
                f"/api/v1/audits/{audit_id}/indents",
                json={
                    "scope_risk_id": sr["id"],
                    "title": "Q3 Production Change Tickets Export",
                    "request_description": "Attach CSV export of all approved emergency changes.",
                    "spoc_email": "spoc.it@xyzbank.in",
                },
            ),
            201,
            "POST /audits/{id}/indents",
        )
        ev_csv = _make_csv([["TicketID", "Approver", "Status"], ["CHG-101", "cto@xyzbank.in", "APPROVED"], ["CHG-102", "ciso@xyzbank.in", "APPROVED"]])
        _check(
            await aud_cli.post(
                f"/api/v1/audits/{audit_id}/indents/{ind['id']}/evidence",
                files={"file": ("prod_changes_q3.csv", ev_csv, "text/csv")},
            ),
            200,
            "POST /audits/{id}/indents/{ind}/evidence (CSV)",
        )

        # Add & execute CHK steps (one PASS, one FAIL)
        chk1 = _check(
            await aud_cli.post(
                f"/api/v1/audits/{audit_id}/checklists",
                json={"scope_risk_id": sr["id"], "indent_id": ind["id"], "step_title": "Check dual approval on emergency releases", "test_type": "TOE"},
            ),
            201,
            "POST /audits/{id}/checklists (1)",
        )
        _check(
            await aud_cli.patch(
                f"/api/v1/audits/{audit_id}/checklists/{chk1['id']}",
                json={"population_size": 20, "sample_size": 10, "exceptions_count": 0, "result": "PASS", "notes": "All 10 sampled tickets approved."},
            ),
            200,
            "PATCH /audits/{id}/checklists/1 (PASS)",
        )
        chk2 = _check(
            await aud_cli.post(
                f"/api/v1/audits/{audit_id}/checklists",
                json={"scope_risk_id": sr["id"], "step_title": "Verify direct DB access disabled for developers", "test_type": "SUBSTANTIVE"},
            ),
            201,
            "POST /audits/{id}/checklists (2)",
        )
        _check(
            await aud_cli.patch(
                f"/api/v1/audits/{audit_id}/checklists/{chk2['id']}",
                json={"population_size": 15, "sample_size": 15, "exceptions_count": 2, "result": "FAIL", "notes": "Two stale privileged accounts active."},
            ),
            200,
            "PATCH /audits/{id}/checklists/2 (FAIL)",
        )

        # Review note + Timesheet
        note = _check(
            await mgr.post(
                f"/api/v1/audits/{audit_id}/review-notes",
                json={"target_module": "AUD", "target_id": aud["display_id"], "note_text": "Document root cause for the 2 stale admin accounts."},
            ),
            (200, 201),
            "POST /audits/{id}/review-notes",
        )
        _check(await mgr.patch(f"/api/v1/review-notes/{note['id']}/resolve"), 200, "PATCH /review-notes/{id}/resolve")
        _check(
            await aud_cli.post(f"/api/v1/audits/{audit_id}/timesheets", json={"work_date": today.isoformat(), "man_days": "1.50"}),
            (200, 201),
            "POST /audits/{id}/timesheets",
        )

        # 8. Raise OBS (H & M) + ACT + RCA + Promote CAU
        obs_h = _check(
            await mgr.post(
                "/api/v1/observations",
                json={
                    "audit_id": audit_id,
                    "scope_risk_id": sr["id"],
                    "title": "Stale Privileged Accounts Active in CBS",
                    "criteria_condition": "2 separated contractor IDs retained DB write privileges after exit date.",
                    "recommendation": "Automate IAM de-provisioning tied to HRMS exit triggers.",
                    "severity": "H",
                    "is_repeat_finding": False,
                    "observation_owner_email": "cto@xyzbank.in",
                    "raising_workpaper_url": "upload://verified_workpaper_placeholder.pdf",
                },
            ),
            201,
            "POST /observations (H)",
        )
        wp_pdf = _make_pdf("Raising Workpaper — Stale Privileged Accounts", ["Verified IAM extract against HRMS exit roster."])
        _check(
            await mgr.post(
                f"/api/v1/observations/{obs_h['id']}/raising-workpaper",
                files={"file": ("obs_raising_wp.pdf", wp_pdf, "application/pdf")},
            ),
            200,
            "POST /observations/{id}/raising-workpaper (PDF)",
        )
        act = _check(
            await mgr.post(
                f"/api/v1/observations/{obs_h['id']}/actions",
                json={
                    "action_description": "Revoke both stale IDs and deploy automated HRMS-IAM reconciliation.",
                    "action_owner_email": "ciso@xyzbank.in",
                    "department": "IT Security",
                    "target_date": (today + timedelta(days=30)).isoformat(),
                },
            ),
            201,
            "POST /observations/{id}/actions",
        )
        rca = _check(
            await mgr.post(
                f"/api/v1/observations/{obs_h['id']}/rcas",
                json={"category": "SYSTEM_IT", "why_summary": "No automated webhook between HRMS exits and CBS IAM."},
            ),
            201,
            "POST /observations/{id}/rcas",
        )
        _check(await mgr.post(f"/api/v1/rcas/{rca['id']}/promote-cau"), 200, "POST /rcas/{id}/promote-cau")

        # 9. v2.1 Zero-Stall, KNF, BLK & KRA flows
        knf = _check(
            await hia.post("/api/v1/v21/kickoff", json={"audit_id": audit_id, "dept_head_email": "cto@xyzbank.in"}),
            (200, 201),
            "POST /v21/kickoff",
        )
        _check(
            await hia.post(f"/api/v1/v21/kickoff/{knf['id']}/respond", json={"primary_spoc_email": "spoc.it@xyzbank.in"}),
            200,
            "POST /v21/kickoff/{id}/respond",
        )
        blk = _check(
            await hia.post(
                "/api/v1/v21/blockers",
                json={
                    "target_module": "ACT",
                    "target_record_id": act["display_id"],
                    "blocking_dept_head_email": "hr.head@xyzbank.in",
                    "reason": "Waiting on HRMS API sandbox credentials for automated exit sync.",
                },
            ),
            (200, 201),
            "POST /v21/blockers",
        )
        _check(await mgr.post(f"/api/v1/v21/blockers/{blk['id']}/verify", params={"approve": True}), 200, "POST /v21/blockers/{id}/verify")
        _check(
            await hia.post(
                "/api/v1/v21/kra/compute",
                json={
                    "financial_year": FY_LABEL,
                    "quarter": "Q1",
                    "owner_email": "cto@xyzbank.in",
                    "role_bucket": "DEPT_HEAD",
                    "tat_delay_deduction": "2.50",
                    "design_gap_deduction": "5.00",
                },
            ),
            (200, 201),
            "POST /v21/kra/compute",
        )
        _check(await hia.post("/api/v1/v21/zero-stall/run"), 200, "POST /v21/zero-stall/run")

        # 10. Dashboard layouts (personal + official lock on D1)
        layout_payload = {"layout_json": [{"i": "kpi_open", "x": 0, "y": 0, "w": 6, "h": 2}]}
        _check(await hia.put("/api/v1/governance/layout/D1", json=layout_payload), 200, "PUT /governance/layout/D1")
        _check(await hia.post("/api/v1/governance/layout/D1/lock-official", json=layout_payload), 200, "POST /governance/layout/D1/lock-official")

        # 11. Finalize audit
        fin = _check(await hia.post(f"/api/v1/audits/{audit_id}/finalize"), 200, "POST /audits/{id}/finalize")
        print(f"  -> Finalized Audit {aud['display_id']}: score={fin['control_health_score']}, rating={fin['report_rating']}")

        # 12. Real binary & text export verification (DOCX, PPTX, PDF, CSV, ZIP)
        docx_bytes = _check(await hia.get(f"/api/v1/audits/{audit_id}/report/docx"), 200, "GET /audits/{id}/report/docx")
        assert isinstance(docx_bytes, bytes) and docx_bytes[:2] == b"PK" and len(docx_bytes) > 1000
        (out_dir / "xyz_audit_report.docx").write_bytes(docx_bytes)
        d = Document(io.BytesIO(docx_bytes))
        assert any("XYZ" in p.text or "Core Banking" in p.text for p in d.paragraphs), "DOCX missing expected XYZ Bank title"

        pptx_bytes = _check(await hia.get(f"/api/v1/audits/{audit_id}/report/pptx"), 200, "GET /audits/{id}/report/pptx")
        assert isinstance(pptx_bytes, bytes) and pptx_bytes[:2] == b"PK" and len(pptx_bytes) > 1000
        (out_dir / "xyz_audit_report.pptx").write_bytes(pptx_bytes)
        prs = Presentation(io.BytesIO(pptx_bytes))
        assert len(prs.slides) >= 1, "PPTX has no slides"

        pdf_bytes = _check(await hia.get(f"/api/v1/audits/{audit_id}/report/pdf"), 200, "GET /audits/{id}/report/pdf")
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
            names = zf.namelist()
            assert "manifest.json" in names
        (out_dir / "xyz_full_bank_export.zip").write_bytes(zip_bytes)

        # Verify smart search works across newly fixed v2.1 & RCA columns
        search_res = _check(await hia.get("/api/v1/search", params={"q": "HRMS"}), 200, "GET /search?q=HRMS")
        assert len(search_res.get("results", [])) >= 1, "Smart search returned no results for 'HRMS'"

        # Save input fixtures alongside generated exports for one complete test folder
        (out_dir / "fixture_acb_minutes.pdf").write_bytes(acb_pdf)
        (out_dir / "fixture_rbi_circular.docx").write_bytes(circular_docx)
        (out_dir / "fixture_prod_changes_q3.csv").write_bytes(ev_csv)
        (out_dir / "fixture_obs_raising_wp.pdf").write_bytes(wp_pdf)
        sample_pptx = _make_pptx("XYZ Bank Sample Fixture", ["Generated with python-pptx", "SHA-256 verified"])
        (out_dir / "fixture_sample.pptx").write_bytes(sample_pptx)

        # Write logins & complete inventory guide (zero passwords — OTP auth only)
        guide_lines = [
            "# XYZ Small Finance Bank — Seeded Test Data & Logins",
            "",
            f"- **Bank Domain:** `@{DOMAIN}`",
            f"- **Financial Year:** `{FY_LABEL}`",
            "- **Frontend URL:** `http://localhost:3000`",
            "- **Backend API URL:** `http://localhost:8000` (Health: `/readyz`)",
            "- **Auth Model:** **Passwordless 6-digit Email OTP** (zero password columns exist in PRAMAAN).",
            "  - Dev OTP delivery uses SMTP / Mailpit when configured (`docker compose --profile dev up -d mailpit` → `http://localhost:8025`).",
            "",
            "## Tier 1 Portal Users",
            "| Email | Name | Role | Department | Audit Function? |",
            "|---|---|---|---|---|",
        ]
        for email, full_name, role, dept, is_audit in USERS:
            guide_lines.append(f"| `{email}` | {full_name} | `{role}` | {dept} | `{is_audit}` |")
        guide_lines.extend([
            "",
            "## Sample Auditee Contacts (Magic Links)",
            "- `cto@xyzbank.in` — Head of IT / Core Banking",
            "- `ciso@xyzbank.in` — Information Security / Action Owner",
            "- `spoc.it@xyzbank.in` — Audit SPOC (ITGC)",
            "- `branch.fort@xyzbank.in` — Mumbai Fort Flagship Branch Head",
            "- `bc.ops@xyzbank.in` — Apex FinServe BC Partner Owner",
            "- `hr.head@xyzbank.in` — HR Head (Blocker dependency)",
            "",
            "## Files in This Folder (`xyzbank_data/`)",
            "- **Exported Reports:**",
            f"  - `xyz_audit_report.docx` ({len(docx_bytes)} bytes)",
            f"  - `xyz_audit_report.pptx` ({len(pptx_bytes)} bytes)",
            f"  - `xyz_audit_report.pdf` ({len(pdf_bytes)} bytes)",
            f"  - `xyz_acb_board_pack.pptx` ({len(gov_pptx)} bytes)",
            f"  - `xyz_acb_board_pack.pdf` ({len(gov_pdf)} bytes)",
            f"  - `xyz_audit_logs.csv` ({len(csv_bytes)} bytes)",
            f"  - `xyz_full_bank_export.zip` ({len(zip_bytes)} bytes, sha256 `{hashlib.sha256(zip_bytes).hexdigest()[:12]}`)",
            "- **Sample Upload / Test Fixtures:**",
            "  - `fixture_acb_minutes.pdf`",
            "  - `fixture_rbi_circular.docx`",
            "  - `fixture_prod_changes_q3.csv`",
            "  - `fixture_obs_raising_wp.pdf`",
            "  - `fixture_sample.pptx`",
            "",
            "## Seeded Key Record",
            f"- **Finalized Audit:** `{aud['display_id']}` — Score: `{fin['control_health_score']}` / 100.00, Rating: `{fin['report_rating']}`",
            "",
        ])
        (out_dir / "XYZ_BANK_LOGINS_AND_GUIDE.md").write_text("\n".join(guide_lines), encoding="utf-8")

        print(
            f"[OK] All exports verified in {out_dir}: "
            f"DOCX={len(docx_bytes)}B, PPTX={len(pptx_bytes)}B, PDF={len(pdf_bytes)}B, "
            f"GovPPTX={len(gov_pptx)}B, GovPDF={len(gov_pdf)}B, CSV={len(csv_bytes)}B, "
            f"ZIP={len(zip_bytes)}B (sha256={hashlib.sha256(zip_bytes).hexdigest()[:12]})."
        )


def main() -> None:
    parser = argparse.ArgumentParser(description="Clean-slate reset, XYZ Bank seed, and export verification.")
    parser.add_argument("--api-url", default=os.getenv("PRAMAAN_API_URL", "http://127.0.0.1:8000"))
    parser.add_argument("--upload-dir", default=os.getenv("UPLOAD_DIR", "/app/uploads"))
    parser.add_argument("--export-dir", default="/tmp/pramaan_xyz_exports")
    parser.add_argument("--reset", action="store_true", help="Truncate app tables & clean UPLOAD_DIR")
    parser.add_argument("--reset-audit-logs", action="store_true", help="Also truncate audit_logs (migrator/owner role only, non-prod)")
    parser.add_argument("--seed", action="store_true", help="Seed XYZ Bank end-to-end via real API calls and verify exports")
    args = parser.parse_args()

    if not args.reset and not args.seed:
        parser.error("Specify --reset and/or --seed.")

    async def _run() -> None:
        if args.reset:
            await reset_database(reset_audit_logs=args.reset_audit_logs, upload_dir=Path(args.upload_dir))
        if args.seed:
            await run_api_seed_and_verify(args.api_url, Path(args.export_dir))

    # Serialize concurrent runs so one reset cannot wipe another run's active session cookies.
    with open("/tmp/pramaan_seed_xyz_bank.lock", "w", encoding="utf-8") as lock_file:
        fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX)
        try:
            asyncio.run(_run())
        finally:
            fcntl.flock(lock_file.fileno(), fcntl.LOCK_UN)


if __name__ == "__main__":
    main()
