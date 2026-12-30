#!/usr/bin/env python3
"""Live API health & smoke check for PRAMAAN RBIA backend.

Reads /openapi.json, authenticates via Mailpit OTP as HIA_CAE,
and checks all parameterless GET endpoints plus /api/v1/v10/ra-state round-trip.
"""

from __future__ import annotations

import http.cookiejar
import json
import re
import sys
import time
import urllib.error
import urllib.request
from typing import Any

BASE_URL = "http://localhost:8000"
MAILPIT_URL = "http://localhost:8025"
TEST_EMAIL = "hia@xyzbank.in"


def make_opener() -> urllib.request.OpenerDirector:
    jar = http.cookiejar.CookieJar()
    return urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))


def http_json(
    opener: urllib.request.OpenerDirector,
    method: str,
    url: str,
    body: dict[str, Any] | None = None,
    timeout: int = 10,
) -> tuple[int, Any, float]:
    data = json.dumps(body).encode("utf-8") if body is not None else None
    headers = {"Accept": "application/json"}
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    t0 = time.perf_counter()
    try:
        with opener.open(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            dt = (time.perf_counter() - t0) * 1000
            try:
                return resp.status, json.loads(raw), dt
            except json.JSONDecodeError:
                return resp.status, raw[:200], dt
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", errors="replace")
        dt = (time.perf_counter() - t0) * 1000
        try:
            return exc.code, json.loads(raw), dt
        except json.JSONDecodeError:
            return exc.code, raw[:200], dt
    except Exception as exc:  # noqa: BLE001
        dt = (time.perf_counter() - t0) * 1000
        return 0, str(exc), dt


def login_via_mailpit(opener: urllib.request.OpenerDirector, email: str) -> bool:
    code, resp, _ = http_json(
        opener, "POST", f"{BASE_URL}/api/v1/auth/request-otp", {"email": email}
    )
    if code not in (200, 202):
        print(f"[AUTH] request-otp failed: {code} {resp}")
        return False

    time.sleep(0.5)
    raw_opener = make_opener()
    m_code, msgs, _ = http_json(raw_opener, "GET", f"{MAILPIT_URL}/api/v1/messages")
    if m_code != 200 or not isinstance(msgs, dict) or not msgs.get("messages"):
        print(f"[AUTH] Mailpit read failed: {m_code} {msgs}")
        return False

    otp = None
    for msg in msgs["messages"][:10]:
        msg_id = msg.get("ID")
        c2, detail, _ = http_json(raw_opener, "GET", f"{MAILPIT_URL}/api/v1/message/{msg_id}")
        if c2 != 200 or not isinstance(detail, dict):
            continue
        to_list = [t.get("Address", "") for t in detail.get("To", [])]
        if email.lower() not in [a.lower() for a in to_list]:
            continue
        text = (detail.get("Text") or "") + " " + (detail.get("HTML") or "")
        match = re.search(r"\b(\d{6})\b", text)
        if match:
            otp = match.group(1)
            break

    if not otp:
        print(f"[AUTH] Could not find 6-digit OTP for {email} in Mailpit.")
        return False

    v_code, v_resp, _ = http_json(
        opener, "POST", f"{BASE_URL}/api/v1/auth/verify-otp", {"email": email, "otp": otp}
    )
    if v_code != 200:
        print(f"[AUTH] verify-otp failed: {v_code} {v_resp}")
        return False

    print(f"[AUTH] Logged in as {email} (status {v_code})")
    return True


def main() -> int:
    anon = make_opener()
    status, spec, _ = http_json(anon, "GET", f"{BASE_URL}/openapi.json")
    if status != 200 or not isinstance(spec, dict):
        print(f"ERROR: Could not fetch OpenAPI schema: {status} {spec}")
        return 1

    paths: dict[str, Any] = spec.get("paths", {})
    print(f"Discovered {len(paths)} API paths in OpenAPI schema.\n")

    opener = make_opener()
    authed = login_via_mailpit(opener, TEST_EMAIL)
    if not authed:
        print("Proceeding without auth (protected routes will return 401/403).\n")

    ok: list[tuple[str, int, float]] = []
    client_err: list[tuple[str, int, float, str]] = []
    server_err: list[tuple[str, int, float, str]] = []
    skipped = 0

    for path in sorted(paths.keys()):
        methods = paths[path]
        if "get" not in methods:
            skipped += 1
            continue
        if "{" in path:
            skipped += 1
            continue
        code, body, dt = http_json(opener, "GET", f"{BASE_URL}{path}")
        if 200 <= code < 300:
            ok.append((path, code, dt))
            print(f"  OK  {code}  {dt:6.1f}ms  GET {path}")
        elif 400 <= code < 500:
            detail = body.get("detail", body) if isinstance(body, dict) else body
            client_err.append((path, code, dt, str(detail)[:120]))
            print(f"  4XX {code}  {dt:6.1f}ms  GET {path}  -> {str(detail)[:90]}")
        else:
            detail = body.get("detail", body) if isinstance(body, dict) else body
            server_err.append((path, code, dt, str(detail)[:120]))
            print(f"  ERR {code}  {dt:6.1f}ms  GET {path}  -> {str(detail)[:90]}")

    # Check PUT /api/v1/v10/ra-state round-trip (idempotent write of current state)
    if authed:
        c_get, cur_state, _ = http_json(opener, "GET", f"{BASE_URL}/api/v1/v10/ra-state")
        if c_get == 200 and isinstance(cur_state, dict):
            c_put, put_resp, dt_put = http_json(
                opener, "PUT", f"{BASE_URL}/api/v1/v10/ra-state", cur_state
            )
            if c_put == 200:
                print(f"\n  OK  {c_put}  {dt_put:6.1f}ms  PUT /api/v1/v10/ra-state (idempotent round-trip)")
            else:
                server_err.append(("/api/v1/v10/ra-state [PUT]", c_put, dt_put, str(put_resp)[:120]))
                print(f"\n  ERR {c_put}  {dt_put:6.1f}ms  PUT /api/v1/v10/ra-state  -> {str(put_resp)[:90]}")

    print("\n" + "=" * 68)
    print(f"SUMMARY: {len(ok)} OK | {len(client_err)} 4xx | {len(server_err)} 5xx/net | {skipped} skipped (non-GET or parameterized)")
    print("=" * 68)

    if server_err:
        print("\nFAILURES (5xx / network):")
        for path, code, dt, detail in server_err:
            print(f"  - {code} {path}: {detail}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
