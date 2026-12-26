"""Live full-CRUD API smoke test against the running Docker stack.

Runs against http://localhost:8000 + Mailpit (real OTP email) and performs a
POST -> GET -> PATCH/PUT lifecycle across every module. Any 4xx/5xx fails the run.

Usage (inside backend container):
    MAILPIT_URL=http://mailpit:8025 python tests/live_e2e_smoke.py
Usage (from host with httpx installed):
    MAILPIT_URL=http://localhost:8025 python backend/tests/live_e2e_smoke.py
"""
from __future__ import annotations

import os
import re
import sys
import time
from datetime import date, timedelta
from typing import Any

import httpx

API_URL = os.getenv("API_URL", "http://localhost:8000").rstrip("/")
MAILPIT_URL = os.getenv("MAILPIT_URL", "http://localhost:8025").rstrip("/")
ORIGIN = os.getenv("ORIGIN", "http://localhost:3000").rstrip("/")
HIA_EMAIL = os.getenv("HIA_EMAIL", "hia@yourbank.com")

PDF_BYTES = (
    b"%PDF-1.4\n"
    b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n"
    b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n"
    b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 200 200] >>\nendobj\n"
    b"trailer\n<< /Root 1 0 R >>\n%%EOF\n"
)

PASSED: list[str] = []
FAILED: list[tuple[str, str]] = []


def record(label: str, ok: bool, detail: str = "") -> bool:
    if ok:
        PASSED.append(label)
        print(f"[PASS] {label}")
    else:
        FAILED.append((label, detail))
        print(f"[FAIL] {label} :: {detail}")
    return ok


def check(resp: httpx.Response, label: str, allowed: tuple[int, ...] = (200, 201)) -> bool:
    ok = resp.status_code in allowed
    detail = "" if ok else f"HTTP {resp.status_code}: {resp.text[:500]}"
    return record(f"{label} -> {resp.status_code}", ok, detail)


def get_json(resp: httpx.Response) -> Any:
    try:
        return resp.json()
    except Exception:
        return None


def fetch_mailpit_otp(mailpit: httpx.Client, prior_ids: set[str], recipient: str) -> str:
    deadline = time.time() + 15
    msg_id: str | None = None
    while time.time() < deadline and not msg_id:
        r = mailpit.get("/api/v1/messages", params={"limit": 50})
        r.raise_for_status()
        for m in r.json().get("messages", []):
            tos = {t.get("Address", "").lower() for t in (m.get("To") or [])}
            if m.get("ID") not in prior_ids and recipient.lower() in tos:
                msg_id = m["ID"]
                break
        if not msg_id:
            time.sleep(0.5)
    if not msg_id:
        raise RuntimeError(f"No Mailpit OTP message arrived for {recipient}")
    detail = mailpit.get(f"/api/v1/message/{msg_id}")
    detail.raise_for_status()
    payload = detail.json()
    text = " ".join(str(payload.get(k, "")) for k in ("Text", "HTML", "Snippet"))
    match = re.search(r"\b(\d{6})\b", text)
    if not match:
        raise RuntimeError(f"Could not parse 6-digit OTP from Mailpit message: {text[:200]}")
    return match.group(1)


def main() -> int:
    suffix = str(int(time.time()))
    today = date.today()
    future_date = (today + timedelta(days=30)).isoformat()

    with httpx.Client(base_url=MAILPIT_URL, timeout=15.0) as mailpit, httpx.Client(
        base_url=API_URL,
        timeout=30.0,
        follow_redirects=True,
        headers={"Origin": ORIGIN, "User-Agent": "rbia-live-e2e-smoke/1.0"},
    ) as client:
        # ---------------------------------------------------------------- health
        r = client.get("/healthz")
        check(r, "GET /healthz", (200,))

        # ------------------------------------------------------------ auth OTP
        prior = mailpit.get("/api/v1/messages", params={"limit": 50})
        prior_ids = {m["ID"] for m in prior.json().get("messages", [])} if prior.status_code == 200 else set()

        r = client.post("/api/v1/auth/request-otp", json={"email": HIA_EMAIL})
        if check(r, "POST /api/v1/auth/request-otp", (200,)):
            otp = fetch_mailpit_otp(mailpit, prior_ids, HIA_EMAIL)
            record("GET Mailpit OTP message (6-digit)", bool(otp), f"otp={otp}")
            r = client.post("/api/v1/auth/verify-otp", json={"email": HIA_EMAIL, "otp": otp})
            check(r, "POST /api/v1/auth/verify-otp", (200,))
        else:
            otp = ""
            record("GET Mailpit OTP message (6-digit)", False, "skipped: OTP request failed")

        r = client.get("/api/v1/auth/me")
        check(r, "GET /api/v1/auth/me", (200,))

        # ------------------------------------------------------- policy & setup
        r = client.get("/api/v1/admin/policy-config")
        check(r, "GET /api/v1/admin/policy-config", (200,))
        policy_payload = {
            "bank_name": "Small Finance Bank",
            "primary_domain": "yourbank.com",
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
            "acb_resolution_note": "live e2e smoke policy save",
        }
        r = client.put("/api/v1/admin/policy-config", json=policy_payload)
        check(r, "PUT /api/v1/admin/policy-config", (200,))
        r = client.get("/api/v1/admin/policy-config")
        check(r, "GET /api/v1/admin/policy-config (after PUT)", (200,))

        # ------------------------------------------------------------ entities
        entity_id: int | None = None
        r = client.post(
            "/api/v1/entities",
            json={
                "entity_name": f"Live E2E Entity {suffix}",
                "entity_type": "IT_SYSTEM",
                "business_activity": "Core banking transaction processing",
                "department_head_email": "it.head@yourbank.com",
                "is_fraud_prone": False,
                "is_aml_cft": True,
                "is_critical_it": True,
                "is_new_business_line": False,
                "is_outsourced": False,
            },
        )
        if check(r, "POST /api/v1/entities", (201,)):
            entity_id = get_json(r).get("id")
        r = client.get("/api/v1/entities")
        check(r, "GET /api/v1/entities", (200,))

        # --------------------------------------------------------- methodology
        methodology_id: int | None = None
        r = client.post("/api/v1/methodologies", json={"name": f"Live E2E Methodology {suffix}"})
        if check(r, "POST /api/v1/methodologies", (201,)):
            methodology_id = get_json(r).get("id")
        if methodology_id:
            r = client.post(f"/api/v1/methodologies/{methodology_id}/load-sfb-benchmark")
            check(r, "POST /api/v1/methodologies/{id}/load-sfb-benchmark", (200,))
            r = client.post(
                f"/api/v1/methodologies/{methodology_id}/upload-minutes",
                files={"file": ("acb_minutes.pdf", PDF_BYTES, "application/pdf")},
            )
            check(r, "POST /api/v1/methodologies/{id}/upload-minutes (PDF)", (200,))
            r = client.post(
                f"/api/v1/methodologies/{methodology_id}/lock",
                json={
                    "acb_resolution_date": today.isoformat(),
                    "acb_reference_number": f"ACB/E2E/{suffix}",
                    "acb_minutes_pdf_url": "upload://acb_minutes.pdf",
                },
            )
            check(r, "POST /api/v1/methodologies/{id}/lock", (200,))
        else:
            record("POST load-sfb-benchmark/upload-minutes/lock", False, "skipped: no methodology id")

        # ------------------------------------------------------ risk assessment
        era_id: int | None = None
        if entity_id and methodology_id:
            r = client.post(
                "/api/v1/eras",
                json={
                    "entity_id": entity_id,
                    "methodology_id": methodology_id,
                    "financial_year": "FY 2026-27",
                    "scores": [{"param_number": n, "score": 2, "raw_fact": "e2e"} for n in range(1, 10)],
                },
            )
            if check(r, "POST /api/v1/eras", (201,)):
                era_id = get_json(r).get("id")
        else:
            record("POST /api/v1/eras", False, "skipped: missing entity/methodology id")
        r = client.get("/api/v1/eras")
        check(r, "GET /api/v1/eras", (200,))

        # ------------------------------------------------------ matrix & plan
        r = client.get("/api/v1/planning/matrix")
        check(r, "GET /api/v1/planning/matrix", (200,))
        r = client.post("/api/v1/planning/auto-generate-plan")
        check(r, "POST /api/v1/planning/auto-generate-plan", (200, 201))

        # ------------------------------------------------- universes & crosswalk
        cause_id: int | None = None
        risk_id: int | None = None
        control_id: int | None = None
        clause_id: int | None = None
        r = client.post(
            "/api/v1/universes/causes",
            json={"title": f"E2E Cause {suffix}", "description": "Live e2e cause", "category": "PROCESS"},
        )
        if check(r, "POST /api/v1/universes/causes (CAU)", (201,)):
            cause_id = get_json(r).get("id")
        r = client.post(
            "/api/v1/universes/risks",
            json={
                "cause_id": cause_id,
                "risk_event": f"E2E risk event {suffix}",
                "potential_consequence": "E2E financial loss",
            },
        )
        if check(r, "POST /api/v1/universes/risks (RSK)", (201,)):
            risk_id = get_json(r).get("id")
        r = client.post(
            "/api/v1/universes/controls",
            json={
                "risk_id": risk_id,
                "control_title": f"E2E Control {suffix}",
                "control_description": "Dual approval check",
                "control_type": "PREVENTIVE",
                "automation_level": "MANUAL",
                "default_control_owner_email": "it.head@yourbank.com",
            },
        )
        if check(r, "POST /api/v1/universes/controls (CTR)", (201,)):
            control_id = get_json(r).get("id")
        r = client.post(
            "/api/v1/universes/indents",
            json={"control_id": control_id, "title": "E2E Indent Template", "request_description": "Provide logs"},
        )
        check(r, "POST /api/v1/universes/indents (IND template)", (201,))
        r = client.post(
            "/api/v1/universes/checklists",
            json={
                "control_id": control_id,
                "step_title": "E2E Checklist Template",
                "test_procedure": "Sample and verify",
                "test_type": "TOE",
            },
        )
        check(r, "POST /api/v1/universes/checklists (CHK template)", (201,))
        r = client.post(
            "/api/v1/crosswalk/clauses",
            json={
                "framework_name": f"RBI E2E Framework {suffix}",
                "version": "2026",
                "clause_number": "51K",
                "clause_title": "Risk based internal audit",
                "requirement_text": "Maintain risk based audit plan.",
            },
        )
        if check(r, "POST /api/v1/crosswalk/clauses (STD)", (201,)):
            clause_id = get_json(r).get("id")
        r = client.post(
            "/api/v1/crosswalk/mappings",
            json={"control_id": control_id, "standard_clause_id": clause_id},
        )
        check(r, "POST /api/v1/crosswalk/mappings (CSM)", (201,))
        r = client.get("/api/v1/universes")
        check(r, "GET /api/v1/universes", (200,))
        r = client.get("/api/v1/crosswalk")
        check(r, "GET /api/v1/crosswalk", (200,))

        # ------------------------------------------------------- audit workspace
        audit_id: int | None = None
        scope_risk_id: int | None = None
        indent_id: int | None = None
        checklist_id: int | None = None
        if entity_id:
            r = client.post(
                "/api/v1/audits",
                json={
                    "entity_id": entity_id,
                    "audit_title": f"E2E Audit {suffix}",
                    "audit_spoc_email": "spoc@yourbank.com",
                },
            )
            if check(r, "POST /api/v1/audits", (201,)):
                audit_id = get_json(r).get("id")
        else:
            record("POST /api/v1/audits", False, "skipped: no entity id")

        if audit_id:
            r = client.post(
                f"/api/v1/audits/{audit_id}/scope-risks",
                json={
                    "risk_title": f"E2E Scoped Risk {suffix}",
                    "cause_title": "E2E Cause",
                    "control_title": "E2E Control",
                    "promote_to_master": False,
                    "p1_fin": 3,
                    "p2_reg": 2,
                    "p3_ops": 2,
                    "p4_rep": 1,
                    "p5_cust": 1,
                    "frequency": 2,
                },
            )
            if check(r, "POST /api/v1/audits/{id}/scope-risks", (201,)):
                scope_risk_id = get_json(r).get("id")
            r = client.post(
                f"/api/v1/audits/{audit_id}/indents",
                json={
                    "scope_risk_id": scope_risk_id,
                    "title": f"E2E Indent {suffix}",
                    "request_description": "Share CBS change logs",
                    "spoc_email": "spoc@yourbank.com",
                },
            )
            if check(r, "POST /api/v1/audits/{id}/indents", (201,)):
                indent_id = get_json(r).get("id")
            if indent_id:
                r = client.post(
                    f"/api/v1/audits/{audit_id}/indents/{indent_id}/evidence",
                    files={"file": ("evidence.pdf", PDF_BYTES, "application/pdf")},
                )
                check(r, "POST /api/v1/audits/{id}/indents/{indent}/evidence (PDF)", (200,))
            r = client.post(
                f"/api/v1/audits/{audit_id}/checklists",
                json={"scope_risk_id": scope_risk_id, "indent_id": indent_id, "step_title": "Verify CAB approval", "test_type": "TOE"},
            )
            if check(r, "POST /api/v1/audits/{id}/checklists", (201,)):
                checklist_id = get_json(r).get("id")
            if scope_risk_id:
                r = client.patch(
                    f"/api/v1/audits/{audit_id}/scope-risks/{scope_risk_id}/residual",
                    json={"residual_magnitude": 2, "residual_frequency": 1, "control_effectiveness": "EFFECTIVE"},
                )
                check(r, "PATCH /api/v1/audits/{id}/scope-risks/{risk}/residual", (200,))
            r = client.post(f"/api/v1/audits/{audit_id}/scope-risks/{scope_risk_id}/sign-off")
            check(r, "POST /api/v1/audits/{id}/scope-risks/{risk}/sign-off", (200,))
            if checklist_id:
                r = client.patch(
                    f"/api/v1/audits/{audit_id}/checklists/{checklist_id}",
                    json={
                        "population_size": 25,
                        "sample_size": 10,
                        "exceptions_count": 0,
                        "result": "PASS",
                        "notes": "E2E tested",
                    },
                )
                check(r, "PATCH /api/v1/audits/{id}/checklists/{chk}", (200,))
            r = client.get(f"/api/v1/audits/{audit_id}/workspace")
            check(r, "GET /api/v1/audits/{id}/workspace", (200,))
        else:
            record("Audit workspace lifecycle", False, "skipped: no audit id")

        # ------------------------------------------------------------- findings
        obs_id: int | None = None
        action_id: int | None = None
        if audit_id:
            r = client.post(
                "/api/v1/observations",
                json={
                    "audit_id": audit_id,
                    "scope_risk_id": scope_risk_id,
                    "title": f"E2E Observation {suffix}",
                    "criteria_condition": "Policy requires dual CAB approval.",
                    "recommendation": "Enforce automated CAB gate.",
                    "severity": "H",
                    "is_repeat_finding": False,
                    "observation_owner_email": "owner@yourbank.com",
                    "raising_workpaper_url": "upload://pending.pdf",
                },
            )
            if check(r, "POST /api/v1/observations", (201,)):
                obs_id = get_json(r).get("id")
        else:
            record("POST /api/v1/observations", False, "skipped: no audit id")

        if obs_id:
            r = client.post(
                f"/api/v1/observations/{obs_id}/raising-workpaper",
                files={"file": ("raising_workpaper.pdf", PDF_BYTES, "application/pdf")},
            )
            check(r, "POST /api/v1/observations/{id}/raising-workpaper (PDF)", (200,))
            r = client.post(
                f"/api/v1/observations/{obs_id}/actions",
                json={
                    "action_description": f"E2E Remediation Action {suffix}",
                    "action_owner_email": "owner@yourbank.com",
                    "department": "IT Operations",
                    "target_date": future_date,
                },
            )
            if check(r, "POST /api/v1/observations/{id}/actions", (201,)):
                action_id = get_json(r).get("id")
            r = client.post(
                f"/api/v1/observations/{obs_id}/rcas",
                json={"category": "SYSTEM_IT", "why_summary": "Manual override bypassed CAB gate."},
            )
            check(r, "POST /api/v1/observations/{id}/rcas", (201,))
        else:
            record("OBS workpaper/actions/RCA", False, "skipped: no obs id")

        if action_id:
            r = client.post(
                f"/api/v1/actions/{action_id}/closure-workpaper",
                files={"file": ("closure_workpaper.pdf", PDF_BYTES, "application/pdf")},
            )
            check(r, "POST /api/v1/actions/{id}/closure-workpaper (PDF)", (200,))
            r = client.patch(
                f"/api/v1/actions/{action_id}",
                json={
                    "status": "VERIFIED_CLOSED",
                    "management_comments": "Closed in E2E",
                    "closure_workpaper_url": "upload://closure_workpaper.pdf",
                },
            )
            check(r, "PATCH /api/v1/actions/{id} (VERIFIED_CLOSED)", (200,))
        else:
            record("ACT closure lifecycle", False, "skipped: no action id")

        if audit_id:
            for fmt in ("pptx", "docx", "pdf"):
                r = client.get(f"/api/v1/audits/{audit_id}/report/{fmt}")
                ok = check(r, f"GET /api/v1/audits/{{id}}/report/{fmt}", (200,))
                if ok:
                    record(
                        f"Report {fmt} binary payload non-empty/valid",
                        len(r.content) > 100 and r.content[:2] in (b"PK", b"%P"),
                        f"len={len(r.content)} head={r.content[:8]!r}",
                    )

        # ----------------------------------------------------------- governance
        for tab in ("D1", "D2", "D3", "D4", "D5"):
            r = client.get(f"/api/v1/governance/metrics/{tab}")
            check(r, f"GET /api/v1/governance/metrics/{tab}", (200,))
        for fmt in ("pptx", "pdf"):
            r = client.get(f"/api/v1/governance/export/{fmt}")
            ok = check(r, f"GET /api/v1/governance/export/{fmt}", (200,))
            if ok:
                record(
                    f"Governance export {fmt} binary payload non-empty/valid",
                    len(r.content) > 100 and r.content[:2] in (b"PK", b"%P"),
                    f"len={len(r.content)}",
                )

        # ---------------------------------------------------------------- admin
        r = client.post(
            "/api/v1/admin/users",
            json={
                "email": f"e2e.user.{suffix}@yourbank.com",
                "full_name": "E2E Auditor",
                "role": "Auditor",
                "department": "Internal Audit",
                "is_audit_function": True,
            },
        )
        check(r, "POST /api/v1/admin/users", (201,))
        r = client.post(
            "/api/v1/admin/domains",
            json={"domain": f"e2e{suffix}.yourbank.com", "is_external_vendor_override": False},
        )
        check(r, "POST /api/v1/admin/domains", (201,))
        r = client.post(
            "/api/v1/admin/custom-fields",
            json={
                "target_module": "OBS",
                "field_key": f"e2e_field_{suffix}",
                "label": "E2E Field",
                "field_type": "TEXT",
                "is_required": False,
            },
        )
        check(r, "POST /api/v1/admin/custom-fields", (201,))
        r = client.get("/api/v1/logs")
        check(r, "GET /api/v1/logs", (200,))

        # ------------------------------------------------------------ logout
        r = client.post("/api/v1/auth/logout")
        check(r, "POST /api/v1/auth/logout", (200,))

    print("\n================ LIVE E2E SMOKE SUMMARY ================")
    print(f"PASSED: {len(PASSED)}  FAILED: {len(FAILED)}")
    for label, detail in FAILED:
        print(f"  - {label}: {detail}")
    return 0 if not FAILED else 1


if __name__ == "__main__":
    sys.exit(main())
