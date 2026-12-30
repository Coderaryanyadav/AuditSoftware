"""Pure-Python deterministic engine converted from `RBI_RBIA_Audit_Universe_Scoring_Engine_v13.xlsx`.

Encodes the 7-sheet v13 workbook rules with zero external dependencies and zero `float`:
- Generator: Indian FY window (01 Apr -> 31 Mar), target RA tab name (`RA2627`), prior RA tab (`RA2526`/`Baseline`).
- Audit_Universe_Master: Lifecycle eligibility (`Active`, `Sunset / Excluded`, `Future (Post Plan FY)`, `Missing Discovery Date`).
- Methodology_Thresholds: Sequential Inherent order (`P2, P3, P6, P8, P9`) and Control order (`P1, P4, P5, P7`).
- Generator KPIs: live aggregation across Master Entities, Active/Sunset/Future, Audits Due, Cell C (EH), Completed, Deferred.
"""
from __future__ import annotations

from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

ONE_DP = Decimal("0.1")
HUNDRED = Decimal("100")


def _pct_1dp(part: int, whole: int) -> str:
    """Pure-Decimal percentage rounded HALF_UP to 1 decimal place (zero float)."""
    if whole <= 0:
        return "0.0"
    return str(((Decimal(part) * HUNDRED) / Decimal(whole)).quantize(ONE_DP, rounding=ROUND_HALF_UP))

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


def next_fy_ra_tab_name(fy_start_year: int) -> str:
    """Return next financial year RA sheet name (e.g. 2027 -> 'RA2829')."""
    ny = fy_start_year + 1
    return f"RA{ny % 100:02d}{(ny + 1) % 100:02d}"


def quarterly_workload_breakdown(
    annual_plan_rows: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Mirror Generator Section 4: Quarterly Audit Workload Breakdown."""
    windows = {
        "Q1": "Apr – Jun",
        "Q2": "Jul – Sep",
        "Q3": "Oct – Dec",
        "Q4": "Jan – Mar",
    }
    total = len(annual_plan_rows)
    out: list[dict[str, Any]] = []
    for q in ("Q1", "Q2", "Q3", "Q4"):
        q_rows = [r for r in annual_plan_rows if str(r.get("scheduled_quarter", "")).upper() == q]
        priority = sum(1 for r in q_rows if r.get("composite_rating") in ("EH", "VH"))
        standard = len(q_rows) - priority
        pct = _pct_1dp(len(q_rows), total)
        out.append({
            "quarter": q,
            "calendar_window": windows[q],
            "priority_count": priority,
            "standard_count": standard,
            "total": len(q_rows),
            "pct_of_plan": pct,
        })
    return out


def risk_distribution_summary(
    universe_rows: list[dict[str, Any]],
    annual_plan_rows: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Mirror Generator Section 5: Risk Distribution Summary."""
    active_rows = [r for r in universe_rows if not r.get("is_sunset")]
    total_active = len(active_rows)
    tiers = ("EH", "VH", "H", "M", "L")
    out: list[dict[str, Any]] = []
    for tier in tiers:
        tier_active = [r for r in active_rows if r.get("composite_rating") == tier]
        audits_due = sum(1 for r in annual_plan_rows if r.get("composite_rating") == tier)
        yoy_inc = sum(
            1
            for r in tier_active
            if "Increasing" in str(r.get("inherent_trend", ""))
            or "Increasing" in str(r.get("control_trend", ""))
        )
        pct = _pct_1dp(len(tier_active), total_active)
        out.append({
            "rating": tier,
            "active_entities": len(tier_active),
            "pct_universe": pct,
            "audits_due": audits_due,
            "yoy_increasing": yoy_inc,
        })
    return out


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
        "next_ra_tab": next_fy_ra_tab_name(fy_start_year),
        "fy_start": fy_start.isoformat(),
        "fy_end": fy_end.isoformat(),
        "master_entities": total,
        "active_entities": active,
        "sunset_excluded": sunset,
        "scheduled_audits_due": len(annual_plan_rows),
        "cell_c_eh": cell_c_eh,
        "completed_in_fy": completed,
        "deferred_carried_forward": deferred,
        "quarterly_breakdown": quarterly_workload_breakdown(annual_plan_rows),
        "risk_distribution": risk_distribution_summary(universe_rows, annual_plan_rows),
    }
