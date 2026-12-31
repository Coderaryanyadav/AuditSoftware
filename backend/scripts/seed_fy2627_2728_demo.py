#!/usr/bin/env python3
"""Seed domain-accurate Indian Small Finance Bank (SFB) IT/IS RBIA data for FY 2627 & FY 2728.

Maps each of the 26 real auditable entities by NAME to realistic P1-P9 scores
(p8, p2, p6, p3, p9, p1, p4, p5, p7) aligned with RBI Master Direction on IT Governance
and Information Security expectations for SFBs.
"""

from __future__ import annotations

import copy
import sys

sys.path.insert(0, "backend/scripts")
import check_all_apis as api  # noqa: E402

BASE = api.BASE_URL

# Exact entity-name -> (p8, p2, p6, p3, p9, p1, p4, p5, p7)
ENTITY_SCORES: dict[str, tuple[int, int, int, int, int, int, int, int, int]] = {
    # EH / VH — Critical Cyber, Payment & Regulatory-Sensitive (Q1)
    "Authentication Framework for Customers": (3, 3, 3, 2, 2, 3, 3, 2, 3),
    "Advanced Real-time Threat Defence and Management": (3, 3, 3, 2, 2, 3, 2, 3, 3),
    "Patch, Vulnerability and Change Management": (3, 2, 3, 2, 2, 3, 3, 2, 2),
    "Network Management and Security": (3, 2, 3, 2, 2, 2, 3, 2, 2),
    "Straight Through Processing": (3, 3, 2, 2, 2, 3, 2, 2, 2),
    "Third-Party Arrangements": (3, 2, 3, 2, 2, 2, 2, 2, 3),
    "Continuous Surveillance": (3, 2, 3, 2, 1, 2, 2, 2, 2),

    # H — High-Impact Access, Data & Application Security (Q2)
    "User Access Management": (3, 2, 2, 1, 2, 2, 2, 1, 2),
    "Application Security Life Cycle": (3, 2, 2, 2, 1, 2, 2, 1, 2),
    "Data Leak Prevention": (2, 2, 3, 1, 2, 2, 2, 2, 1),
    "Data Migration Controls": (2, 3, 2, 2, 1, 2, 1, 2, 2),
    "Cryptographic Controls": (2, 2, 2, 1, 2, 2, 2, 1, 2),
    "Maintenance, Monitoring, and Analysis of Audit Logs": (2, 2, 2, 1, 1, 2, 2, 2, 2),
    "Preventing Execution of Unauthorised Software": (2, 2, 2, 1, 1, 2, 2, 1, 2),

    # M — Moderate Operational & Infrastructure Controls (Q3)
    "Secure Configuration": (2, 1, 2, 1, 1, 2, 1, 1, 2),
    "Capacity Management": (2, 2, 1, 1, 1, 1, 1, 1, 2),
    "Secure Mail and Messaging Systems": (2, 1, 2, 1, 1, 1, 2, 1, 1),
    "Controls on Teleworking": (2, 1, 2, 1, 1, 2, 1, 1, 1),

    # L — Stable Physical & Administrative Controls (Q4)
    "Physical and Environmental Controls": (1, 1, 1, 1, 1, 1, 1, 1, 1),
    "Inventory Management": (1, 1, 1, 2, 1, 1, 1, 1, 1),
    "Removable Media": (1, 1, 1, 1, 1, 1, 1, 1, 2),
}

DEFAULT_MODERATE = (2, 2, 2, 1, 1, 2, 1, 1, 2)


def main() -> int:
    hia = api.make_opener()
    if not api.login_via_mailpit(hia, "hia@xyzbank.in"):
        print("ERROR: Could not log in as hia@xyzbank.in")
        return 1

    # 1. Configurator — distinct weights for FY 2627 vs FY 2728
    _, wb_2627, _ = api.http_json(hia, "GET", f"{BASE}/api/v1/v10/workbook?active_fy=FY%202627")
    m_2627 = copy.deepcopy(wb_2627["methodology"])
    for r in m_2627["table_1a"]:
        if r.get("param_number") == 2:
            r["weight_num"] = "24.00"
        elif r.get("param_number") == 3:
            r["weight_num"] = "16.00"
    api.http_json(
        hia,
        "PUT",
        f"{BASE}/api/v1/v10/methodology?active_fy=FY%202627",
        {
            "table_1a": m_2627["table_1a"],
            "table_1b": m_2627["table_1b"],
            "cutoff_low_max": m_2627["cutoff_low_max"],
            "cutoff_medium_max": m_2627["cutoff_medium_max"],
            "matrix_cells": m_2627["matrix_cells"],
        },
    )

    m_2728 = copy.deepcopy(wb_2627["methodology"])
    for r in m_2728["table_1a"]:
        if r.get("param_number") == 2:
            r["weight_num"] = "20.00"
        elif r.get("param_number") == 3:
            r["weight_num"] = "20.00"
    api.http_json(
        hia,
        "PUT",
        f"{BASE}/api/v1/v10/methodology?active_fy=FY%202728",
        {
            "table_1a": m_2728["table_1a"],
            "table_1b": m_2728["table_1b"],
            "cutoff_low_max": m_2728["cutoff_low_max"],
            "cutoff_medium_max": m_2728["cutoff_medium_max"],
            "matrix_cells": m_2728["matrix_cells"],
        },
    )
    print("[OK] Configurator: FY 2627 (P2=24%, P3=16%) | FY 2728 (P2=20%, P3=20%)")

    # 2. Score every entity by its REAL banking risk profile
    entities = wb_2627.get("universe", [])
    rating_counts: dict[str, int] = {}
    for ent in entities:
        eid = ent["entity_id"]
        name = (ent.get("entity_name") or "").strip()
        p8, p2, p6, p3, p9, p1, p4, p5, p7 = ENTITY_SCORES.get(name, DEFAULT_MODERATE)
        c, body, _ = api.http_json(
            hia,
            "PATCH",
            f"{BASE}/api/v1/v10/universe/{eid}?active_fy=FY%202627",
            {
                "p8": p8, "p2": p2, "p6": p6, "p3": p3, "p9": p9,
                "p1": p1, "p4": p4, "p5": p5, "p7": p7,
            },
        )
        if c == 200 and isinstance(body, dict):
            updated = next((r for r in body.get("universe", []) if r["entity_id"] == eid), None)
            if updated:
                rating = updated.get("composite_rating", "?")
                rating_counts[rating] = rating_counts.get(rating, 0) + 1
    print(f"[OK] Domain-accurate scores applied to {len(entities)} entities: {rating_counts}")

    # 3. Risk Assessment — both FY 2627 & FY 2728 active tabs with snapshots
    _, ra_orig, _ = api.http_json(hia, "GET", f"{BASE}/api/v1/v10/ra-state")
    entity_ids = [r["entity_id"] for r in entities]
    ra_next = dict(ra_orig or {})
    ra_next["year_tabs"] = ["FY 2627", "FY 2728"]
    ra_next["blank_years"] = []
    snaps = dict(ra_next.get("snapshots") or {})
    snaps["FY 2627"] = entity_ids
    snaps["FY 2728"] = entity_ids
    ra_next["snapshots"] = snaps
    api.http_json(hia, "PUT", f"{BASE}/api/v1/v10/ra-state", ra_next)

    # 4. Audit Plan — clean slate (no artificial overrides) unless user chooses to move quarters
    api.http_json(hia, "PUT", f"{BASE}/api/v1/v10/plan-overrides", {"fy": "FY 2627", "overrides": {}})
    api.http_json(hia, "PUT", f"{BASE}/api/v1/v10/plan-overrides", {"fy": "FY 2728", "overrides": {}})
    print("[OK] Risk Assessment snapshots & clean Audit Plan ready for FY 2627 and FY 2728")
    return 0


if __name__ == "__main__":
    sys.exit(main())
