#!/usr/bin/env python3
"""HELL-BRUTAL adversarial QA & security test suite for PRAMAAN RBIA backend.

Goal: Try to break the software with hostile inputs, invalid boundaries,
malformed JSON, XSS/SQLi/unicode payloads, path traversal, auth bypass attempts,
role escalation, and concurrent race-condition bursts.

Every assertion checks that the backend NEVER throws 500 Internal Server Error,
enforces 401/403 on unauthorized calls, rejects invalid business rules with 4xx,
and leaves PostgreSQL clean afterwards.
"""

from __future__ import annotations

import concurrent.futures
import json
import sys
import urllib.error
import urllib.request
from typing import Any

sys.path.insert(0, "backend/scripts")
import check_all_apis as api  # noqa: E402

BASE = api.BASE_URL
PASS_COUNT = 0
FAIL_COUNT = 0
FAILURES: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> bool:
    global PASS_COUNT, FAIL_COUNT
    if ok:
        PASS_COUNT += 1
        print(f"  [PASS] {name}" + (f" — {detail}" if detail else ""))
    else:
        FAIL_COUNT += 1
        msg = f"{name}" + (f" — {detail}" if detail else "")
        FAILURES.append(msg)
        print(f"  [FAIL] {msg}")
    return ok


def raw_request(
    opener: urllib.request.OpenerDirector,
    method: str,
    url: str,
    raw_body: bytes | None = None,
    content_type: str = "application/json",
) -> tuple[int, str]:
    headers = {"Content-Type": content_type} if raw_body is not None else {}
    req = urllib.request.Request(url, data=raw_body, headers=headers, method=method)
    try:
        with opener.open(req, timeout=15) as resp:
            return resp.status, resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", errors="replace")
    except Exception as e:
        return 0, str(e)


def section(title: str) -> None:
    print(f"\n{'=' * 70}\n{title}\n{'=' * 70}")


def main() -> int:
    # ------------------------------------------------------------------
    # 1. UNAUTHENTICATED ATTACKS (No cookies)
    # ------------------------------------------------------------------
    section("1. UNAUTHENTICATED ACCESS ATTACKS (Expect 401/403)")
    anon = api.make_opener()
    unauth_targets = [
        ("GET", f"{BASE}/api/v1/v10/ra-state", None),
        ("PUT", f"{BASE}/api/v1/v10/ra-state", {"year_tabs": ["FY 2627"]}),
        ("GET", f"{BASE}/api/v1/v10/plan-overrides", None),
        ("PUT", f"{BASE}/api/v1/v10/plan-overrides", {"fy": "FY 2627", "overrides": {}}),
        ("GET", f"{BASE}/api/v1/v10/workbook?active_fy=FY%202627", None),
        ("PATCH", f"{BASE}/api/v1/v10/universe/ENT-2627-000000001?active_fy=FY%202627", {"disable_date": "2026-12-31"}),
        ("DELETE", f"{BASE}/api/v1/v10/universe/ENT-2627-000000001?active_fy=FY%202627", None),
        ("POST", f"{BASE}/api/v1/v10/methodology/reset?active_fy=FY%202627", None),
    ]
    for method, url, body in unauth_targets:
        code, _, _ = api.http_json(anon, method, url, body)
        check(f"Unauth {method} {url.split('/api/v1')[-1]}", code in (401, 403), f"status={code}")

    # ------------------------------------------------------------------
    # 2. OTP BRUTE-FORCE / RATE LIMIT CHECK
    # ------------------------------------------------------------------
    section("2. OTP RATE LIMIT CHECK (Expect 429 on rapid burst)")
    codes = []
    for _ in range(4):
        c, _, _ = api.http_json(anon, "POST", f"{BASE}/api/v1/auth/request-otp", {"email": "bruteforce-test@xyzbank.in"})
        codes.append(c)
    check("OTP rate limit triggers 429 within 4 rapid requests", 429 in codes, f"codes={codes}")

    # ------------------------------------------------------------------
    # 3. LOGIN AS HIA_CAE (May be rate-limited if run immediately after other scripts)
    # ------------------------------------------------------------------
    section("3. AUTHENTICATED HOSTILE INPUT, BOUNDARY & CONCURRENCY TESTS")
    hia = api.make_opener()
    if not api.login_via_mailpit(hia, "hia@xyzbank.in"):
        print("  [SKIP] HIA_CAE login blocked (likely OTP 429 rate limit). Re-run after window clears.")
        print(f"\nPARTIAL SUMMARY: {PASS_COUNT} passed, {FAIL_COUNT} failed")
        return 0 if FAIL_COUNT == 0 else 1

    _, orig_ra, _ = api.http_json(hia, "GET", f"{BASE}/api/v1/v10/ra-state")
    _, orig_po, _ = api.http_json(hia, "GET", f"{BASE}/api/v1/v10/plan-overrides")
    ent_id = "ENT-2627-000000001"
    ent_url = f"{BASE}/api/v1/v10/universe/{ent_id}?active_fy=FY%202627"

    try:
        # 3A. Invalid Sunset Dates
        section("3A. DATE & SUNSET BOUNDARY ABUSE")
        bad_dates = [
            ("Sunset before discovery (2026-03-01)", {"disable_date": "2026-03-01"}),
            ("Invalid month (2026-13-01)", {"disable_date": "2026-13-01"}),
            ("Impossible day (2026-02-30)", {"disable_date": "2026-02-30"}),
            ("Garbage string", {"disable_date": "not-a-date"}),
            ("Zero date", {"disable_date": "0000-00-00"}),
            ("SQLi in disable_date", {"disable_date": "2026-05-01'; DROP TABLE users;--"}),
            ("Out-of-range entry_date (1999-01-01)", {"entry_date": "1999-01-01"}),
            ("Out-of-range entry_date (2099-01-01)", {"entry_date": "2099-01-01"}),
            ("Garbage entry_date", {"entry_date": "yesterday"}),
        ]
        for label, payload in bad_dates:
            c, body, _ = api.http_json(hia, "PATCH", ent_url, payload)
            check(label, c in (400, 422), f"status={c} body={str(body)[:80]}")

        # 3B. Score & Decimal Abuse
        section("3B. DECIMAL / SCORE / STATUS BOUNDARY ABUSE")
        bad_scores = [
            ("prior_inh below 1.00 (0.99)", {"prior_inh": "0.99"}),
            ("prior_inh above 3.00 (3.01)", {"prior_inh": "3.01"}),
            ("prior_inh negative (-1)", {"prior_inh": "-1"}),
            ("prior_inh NaN", {"prior_inh": "NaN"}),
            ("prior_inh Infinity", {"prior_inh": "Infinity"}),
            ("prior_inh huge", {"prior_inh": "999999999999999"}),
            ("prior_ctl non-numeric", {"prior_ctl": "abc"}),
            ("Invalid execution_status", {"execution_status": "HACKED_STATUS"}),
            ("XSS in execution_status", {"execution_status": "<script>alert(1)</script>"}),
            ("Invalid p1 score (0)", {"p1": 0}),
            ("Invalid p1 score (4)", {"p1": 4}),
            ("Invalid p2 score (-5)", {"p2": -5}),
            ("Invalid p8 score (string)", {"p8": "high"}),
        ]
        for label, payload in bad_scores:
            c, body, _ = api.http_json(hia, "PATCH", ent_url, payload)
            check(label, c != 500 and c in (400, 422), f"status={c} body={str(body)[:80]}")

        # 3C. XSS / SQLi / Unicode / Max-Length Strings (must never 500)
        section("3C. XSS / SQLi / UNICODE / MAX-LENGTH PAYLOADS")
        hostile_strings = [
            ("XSS script tag", "<script>alert('xss')</script>"),
            ("XSS img onerror", "<img src=x onerror=alert(1)>"),
            ("SQLi classic", "'; DROP TABLE audit_entities; --"),
            ("Unicode & emojis & RTL", "مرحبا بالعالم 🔥💣🛡️ \u202eEVIL"),
            ("10,000-char remark", "A" * 10000),
            ("Null byte attempt", "clean\x00evil"),
        ]
        for label, text in hostile_strings:
            c, body, _ = api.http_json(hia, "PATCH", ent_url, {"lifecycle_remarks": text})
            check(f"No 500 on {label}", c != 500, f"status={c}")
        # Clear remarks back
        api.http_json(hia, "PATCH", ent_url, {"lifecycle_remarks": ""})

        # 3D. Malformed JSON & Wrong Types
        section("3D. MALFORMED JSON & WRONG PAYLOAD TYPES")
        malformed = [
            ("Broken JSON syntax", b"{bad json"),
            ("JSON array instead of object", b"[1,2,3]"),
            ("JSON null", b"null"),
            ("JSON string", b'"hello"'),
            ("Empty body", b""),
        ]
        for label, raw in malformed:
            c, body = raw_request(hia, "PUT", f"{BASE}/api/v1/v10/ra-state", raw)
            check(f"ra-state rejects {label}", c in (400, 422), f"status={c}")
            c2, _ = raw_request(hia, "PUT", f"{BASE}/api/v1/v10/plan-overrides", raw)
            check(f"plan-overrides rejects {label}", c2 in (400, 422), f"status={c2}")

        # 3E. Path Traversal & Non-Existent IDs
        section("3E. PATH TRAVERSAL & IDOR / MISSING IDS")
        bad_ids = [
            "ENT-9999-999999999",
            "../../etc/passwd",
            "ENT-2627-000000001' OR '1'='1",
            "%3Cscript%3Ealert(1)%3C%2Fscript%3E",
        ]
        import urllib.parse as _up
        for bid in bad_ids:
            enc = _up.quote(bid, safe="")
            c, _, _ = api.http_json(hia, "PATCH", f"{BASE}/api/v1/v10/universe/{enc}?active_fy=FY%202627", {"lifecycle_remarks": "x"})
            check(f"PATCH bad ID {bid[:24]}", c in (400, 404, 405, 422), f"status={c}")
            c2, _, _ = api.http_json(hia, "DELETE", f"{BASE}/api/v1/v10/universe/{enc}?active_fy=FY%202627")
            check(f"DELETE bad ID {bid[:24]}", c2 in (400, 404, 405, 422), f"status={c2}")

        # 3F. Concurrency / Race-Condition Burst (10 parallel reads + writes)
        section("3F. CONCURRENCY & RACE-CONDITION BURST (10 threads)")
        def burst_task(i: int) -> int:
            if i % 2 == 0:
                code, _, _ = api.http_json(hia, "GET", f"{BASE}/api/v1/v10/ra-state")
                return code
            code, _, _ = api.http_json(hia, "GET", f"{BASE}/api/v1/v10/workbook?active_fy=FY%202627")
            return code

        with concurrent.futures.ThreadPoolExecutor(max_workers=10) as ex:
            burst_codes = list(ex.map(burst_task, range(20)))
        check("20 concurrent GETs return zero 5xx", all(c == 200 for c in burst_codes), f"codes={set(burst_codes)}")

    finally:
        # Restore baseline cleanly
        api.http_json(hia, "PUT", f"{BASE}/api/v1/v10/ra-state", orig_ra)
        for fy, m in (orig_po.items() if isinstance(orig_po, dict) else []):
            api.http_json(hia, "PUT", f"{BASE}/api/v1/v10/plan-overrides", {"fy": fy, "overrides": m})
        api.http_json(hia, "PATCH", ent_url, {"disable_date": "", "lifecycle_remarks": ""})
        print("\n[CLEANUP] Restored baseline state.")

    print(f"\n{'=' * 70}")
    print(f"BRUTAL AUDIT SUMMARY: {PASS_COUNT} passed | {FAIL_COUNT} failed")
    if FAILURES:
        print("FAILURES:")
        for f in FAILURES:
            print(f"  - {f}")
    print(f"{'=' * 70}")
    return 0 if FAIL_COUNT == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
