"""Pure-Python deterministic engine converted from `RBI_RBIA_Audit_Universe_Scoring_Engine_v13.xlsx`.

Encodes the 7-sheet v13 workbook rules with zero external dependencies and zero `float`:
- Generator: Indian FY window (01 Apr -> 31 Mar), target RA tab name (`RA2627`), prior RA tab (`RA2526`/`Baseline`).
- Audit_Universe_Master: Lifecycle eligibility (`Active`, `Sunset / Excluded`, `Future (Post Plan FY)`, `Missing Discovery Date`).
- Methodology_Thresholds: Sequential Inherent order (`P2, P3, P6, P8, P9`) and Control order (`P1, P4, P5, P7`).
- Generator KPIs: live aggregation across Master Entities, Active/Sunset/Future, Audits Due, Cell C (EH), Completed, Deferred.
"""
from __future__ import annotations

from datetime import date
from typing import Any

# Sequential RBI Paragraph 22 order introduced in v13
INHERENT_PARAM_ORDER_V13: tuple[int, ...] = (2, 3, 6, 8, 9)
CONTROL_PARAM_ORDER_V13: tuple[int, ...] = (1, 4, 5, 7)


def fy_window(fy_start_year: int) -> tuple[date, date]:
    """Return Indian Financial Year window: 01-Apr-{year} to 31-Mar-{year+1}."""
    return date(fy_start_year, 4, 1), date(fy_start_year + 1, 3, 31)


def ra_tab_name(fy_label: str) -> str:
    """Convert 'FY 2728' -> 'RA2728'."""
    digits = "".join(ch for ch in fy_label if ch.isdigit())
    return f"RA{digits[-4:]}" if len(digits) >= 4 else "RA2627"


def prior_ra_tab_name(fy_start_year: int) -> str:
    """Return previous year RA sheet name, or 'Baseline (FY 2526)' for FY 2627."""
    if fy_start_year <= 2026:
        return "Baseline (FY 2526)"
    py = fy_start_year - 1
    return f"RA{py % 100:02d}{(py + 1) % 100:02d}"


def lifecycle_status_for_fy(
    discovery_date: date | None,
    sunset_date: date | None,
    fy_start_year: int,
) -> tuple[str, bool]:
    """Mirror Audit_Universe_Master columns F & G (`Lifecycle Status`, `Eligible? 1/0`)."""
    if discovery_date is None:
        return "Missing Discovery Date", False
    fy_start, fy_end = fy_window(fy_start_year)
    if discovery_date > fy_end:
        return "Future (Post Plan FY)", False
    if sunset_date is not None and sunset_date < fy_start:
        return "Sunset / Excluded", False
    return "Active", True


def compute_generator_kpis(
    universe_rows: list[dict[str, Any]],
    annual_plan_rows: list[dict[str, Any]],
    fy_label: str,
    fy_start_year: int,
) -> dict[str, Any]:
    """Mirror Generator sheet Section 2 live executive KPI dashboard."""
    fy_start, fy_end = fy_window(fy_start_year)
    total = len(universe_rows)
    active = sum(1 for r in universe_rows if not r.get("is_sunset"))
    sunset = sum(1 for r in universe_rows if r.get("is_sunset"))
    completed = sum(1 for r in universe_rows if r.get("execution_status") == "Completed")
    deferred = sum(1 for r in universe_rows if r.get("execution_status") == "Deferred")
    cell_c_eh = sum(
        1 for r in universe_rows if not r.get("is_sunset") and r.get("composite_rating") == "EH"
    )
    return {
        "selected_fy": fy_label,
        "ra_tab": ra_tab_name(fy_label),
        "prior_ra_tab": prior_ra_tab_name(fy_start_year),
        "fy_start": fy_start.isoformat(),
        "fy_end": fy_end.isoformat(),
        "master_entities": total,
        "active_entities": active,
        "sunset_excluded": sunset,
        "scheduled_audits_due": len(annual_plan_rows),
        "cell_c_eh": cell_c_eh,
        "completed_in_fy": completed,
        "deferred_carried_forward": deferred,
    }
