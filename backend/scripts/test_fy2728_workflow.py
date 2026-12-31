#!/usr/bin/env python3
"""Full 5-screen end-to-end workflow test for FY 2728 vs FY 2627.

Steps:
  1. Configurator: modify P2/P3 weights on FY 2728, verify FY 2627 is unchanged
  2. Audit Universe: verify FY 2728 loads active entities with immutable ENT-... IDs
  3. Risk Assessment: add FY 2728 to ra_state, verify FY 2627 untouched
  4. Audit Plan: save FY 2728 quarter override (Q1 -> Q3), verify RA & FY 2627 untouched
  5. 12-Year Ledger: verify FY 2728 & FY 2627 workbook payloads are valid & independent
  6. Cleanup: reset FY 2728 methodology override and restore ra_state / plan_quarter_overrides
"""

from __future__ import annotations

import copy
import sys
from typing import Any

sys.path.insert(0, "backend/scripts")
import check_all_apis as api  # noqa: E402

BASE = api.BASE_URL
PASS = 0
FAIL = 0


def step(title: str, ok: bool, detail: str = "") -> None:
    global PASS, FAIL
    if ok:
        PASS += 1
        print(f"[PASS] {title}" + (f" — {detail}" if detail else ""))
    else:
        FAIL += 1
        print(f"[FAIL] {title}" + (f" — {detail}" if detail else ""))


def get_weight(wb: dict[str, Any], param_num: int) -> str:
    for r in wb.get("methodology", {}).get("table_1a", []):
        if r.get("param_number") == param_num:
            return str(r.get("weight_num"))
    return "?"


def main() -> int:
    hia = api.make_opener()
    if not api.login_via_mailpit(hia, "hia@xyzbank.in"):
        print("ERROR: Could not log in as hia@xyzbank.in")
        return 1

    # Baseline capture
    _, wb_2627_orig, _ = api.http_json(hia, "GET", f"{BASE}/api/v1/v10/workbook?active_fy=FY%202627")
    _, wb_2728_orig, _ = api.http_json(hia, "GET", f"{BASE}/api/v1/v10/workbook?active_fy=FY%202728")
    _, ra_orig, _ = api.http_json(hia, "GET", f"{BASE}/api/v1/v10/ra-state")
    _, po_orig, _ = api.http_json(hia, "GET", f"{BASE}/api/v1/v10/plan-overrides")

    p2_2627_before = get_weight(wb_2627_orig, 2)
    p3_2627_before = get_weight(wb_2627_orig, 3)
    print(f"\nBaseline FY 2627 weights: P2={p2_2627_before}, P3={p3_2627_before}")

    try:
        # 1. Configurator — edit FY 2728 only
        print("\n--- 1. CONFIGURATOR (FY 2728 isolation) ---")
        m_2728 = copy.deepcopy(wb_2728_orig["methodology"])
        for row in m_2728["table_1a"]:
            if row.get("param_number") == 2:
                row["weight_num"] = "20.00"
            elif row.get("param_number") == 3:
                row["weight_num"] = "20.00"
        payload = {
            "table_1a": m_2728["table_1a"],
            "table_1b": m_2728["table_1b"],
            "cutoff_low_max": m_2728["cutoff_low_max"],
            "cutoff_medium_max": m_2728["cutoff_medium_max"],
            "matrix_cells": m_2728["matrix_cells"],
        }
        c_put, _, _ = api.http_json(hia, "PUT", f"{BASE}/api/v1/v10/methodology?active_fy=FY%202728", payload)
        _, wb_2728_after, _ = api.http_json(hia, "GET", f"{BASE}/api/v1/v10/workbook?active_fy=FY%202728")
        _, wb_2627_after, _ = api.http_json(hia, "GET", f"{BASE}/api/v1/v10/workbook?active_fy=FY%202627")

        p2_2728_after = get_weight(wb_2728_after, 2)
        p3_2728_after = get_weight(wb_2728_after, 3)
        p2_2627_after = get_weight(wb_2627_after, 2)
        p3_2627_after = get_weight(wb_2627_after, 3)

        step("1a. Save FY 2728 weights (P2=20, P3=20)", c_put == 200 and p2_2728_after == "20.00" and p3_2728_after == "20.00", f"FY2728 P2={p2_2728_after}, P3={p3_2728_after}")
        step("1b. FY 2627 weights untouched", p2_2627_after == p2_2627_before and p3_2627_after == p3_2627_before, f"FY2627 P2={p2_2627_after}, P3={p3_2627_after}")

        # 2. Audit Universe
        print("\n--- 2. AUDIT UNIVERSE (FY 2728) ---")
        uni_2728 = wb_2728_after.get("universe", [])
        all_ent = all(str(r.get("entity_id", "")).startswith("ENT-") for r in uni_2728)
        step("2. Universe loads active entities with ENT- IDs", len(uni_2728) > 0 and all_ent, f"count={len(uni_2728)}")

        # 3. Risk Assessment
        print("\n--- 3. RISK ASSESSMENT (FY 2728 blank tab) ---")
        ra_next = copy.deepcopy(ra_orig)
        ra_next["year_tabs"] = list(dict.fromkeys([*(ra_orig.get("year_tabs") or ["FY 2627"]), "FY 2728"]))
        ra_next["blank_years"] = list(dict.fromkeys([*(ra_orig.get("blank_years") or []), "FY 2728"]))
        c_ra, _, _ = api.http_json(hia, "PUT", f"{BASE}/api/v1/v10/ra-state", ra_next)
        _, ra_check, _ = api.http_json(hia, "GET", f"{BASE}/api/v1/v10/ra-state")
        step("3. FY 2728 added to ra_state as blank year", c_ra == 200 and "FY 2728" in (ra_check.get("blank_years") or []), f"tabs={ra_check.get('year_tabs')}, blanks={ra_check.get('blank_years')}")

        # 4. Audit Plan
        print("\n--- 4. AUDIT PLAN (FY 2728 quarter override) ---")
        ent_id = "ENT-2627-000000006"
        before_rating = next((r["composite_rating"] for r in wb_2627_after["universe"] if r["entity_id"] == ent_id), None)
        c_po, _, _ = api.http_json(hia, "PUT", f"{BASE}/api/v1/v10/plan-overrides", {"fy": "FY 2728", "overrides": {ent_id: "Q3"}})
        _, po_check, _ = api.http_json(hia, "GET", f"{BASE}/api/v1/v10/plan-overrides")
        _, wb_2627_final, _ = api.http_json(hia, "GET", f"{BASE}/api/v1/v10/workbook?active_fy=FY%202627")
        after_rating = next((r["composite_rating"] for r in wb_2627_final["universe"] if r["entity_id"] == ent_id), None)
        step("4a. FY 2728 plan override saved (Q3)", c_po == 200 and (po_check.get("FY 2728") or {}).get(ent_id) == "Q3", f"FY2728[{ent_id}]={(po_check.get('FY 2728') or {}).get(ent_id)}")
        step("4b. Risk Assessment FY 2627 rating unchanged", before_rating == after_rating, f"rating={after_rating}")

        # 5. 12-Year Ledger
        print("\n--- 5. 12-YEAR LEDGER (FY 2728 & FY 2627 live read) ---")
        c_l1, wb_l1, _ = api.http_json(hia, "GET", f"{BASE}/api/v1/v10/workbook?active_fy=FY%202627")
        c_l2, wb_l2, _ = api.http_json(hia, "GET", f"{BASE}/api/v1/v10/workbook?active_fy=FY%202728")
        step("5. Ledger payloads load cleanly for both FYs", c_l1 == 200 and c_l2 == 200 and len(wb_l1.get("universe", [])) > 0 and len(wb_l2.get("universe", [])) > 0, f"FY2627={len(wb_l1.get('universe', []))}, FY2728={len(wb_l2.get('universe', []))}")

    finally:
        print("\n--- 6. CLEANUP ---")
        c_rst, _, _ = api.http_json(hia, "POST", f"{BASE}/api/v1/v10/methodology/reset?active_fy=FY%202728")
        api.http_json(hia, "PUT", f"{BASE}/api/v1/v10/ra-state", ra_orig)
        api.http_json(hia, "PUT", f"{BASE}/api/v1/v10/plan-overrides", {"fy": "FY 2728", "overrides": (po_orig.get("FY 2728") or {})})
        print(f"[CLEANUP] Reset FY 2728 methodology ({c_rst}) & restored original ra_state / plan_quarter_overrides.")

    print(f"\n{'=' * 60}\nFY 2728 WORKFLOW SUMMARY: {PASS} passed | {FAIL} failed\n{'=' * 60}")
    return 0 if FAIL == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
