"""Pure-Decimal RBI RBIA v10-FINAL Workbook Engine.

Implements all 4 workbook sheets dynamically from live PostgreSQL rows:
1. Audit_Universe_RBIA (parameters, scores, trends, matrix cell, escalation, sampling)
2. Methodology_Thresholds (Tables 1A, 1B, 2, and Table 3 Annual Audit Plan Generator)
3. Annual_Audit_Plan (dynamic AAP for active FY, excluding Completed & carrying forward Deferred)
4. Audit_Period_Ledger (12-year rolling execution tracker FY 2627 to FY 3738)
"""
from __future__ import annotations

import calendar
import copy
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation
from typing import Any

from app.core.rbia_engine import (
    RISK_EXPOSURE_MATRIX,
    compute_weighted_axis_score,
    q2,
    rating_from_numeric_score,
)

TWO_DP = Decimal("0.01")
HUNDRED = Decimal("100.00")

FY_START_YEARS = list(range(2026, 2038))
FY_OPTIONS: list[str] = [f"FY {y % 100:02d}{(y + 1) % 100:02d}" for y in FY_START_YEARS]
DEFAULT_ACTIVE_FY = "FY 2627"

SCORE_OPTIONS = (1, 2, 3)
QUARTER_OPTIONS = ("Q1", "Q2", "Q3", "Q4")
LEDGER_STATUS_OPTIONS = ("Planned", "In Progress", "Completed", "Deferred")
CYCLE_OPTIONS = (12, 24, 36)
RATING_LABELS: dict[str, str] = {
    "EH": "Extremely High Risk (EH)",
    "VH": "Very High Risk (VH)",
    "H": "High Risk (H)",
    "M": "Medium Risk (M)",
    "L": "Low Risk (L)",
}
MATRIX_GRID_ROWS: list[dict[str, Any]] = [
    {"row_label": "High Inherent Risk (H)", "keys": ["Cell A", "Cell B", "Cell C"]},
    {"row_label": "Medium Inherent Risk (M)", "keys": ["Cell D", "Cell E", "Cell F"]},
    {"row_label": "Low Inherent Risk (L)", "keys": ["Cell G", "Cell H", "Cell I"]},
]

TABLE_1A: list[dict[str, Any]] = [
    {
        "param_number": 2,
        "parameter": "Proposed changes in business lines / focus",
        "weight_pct": "25%",
        "score_1": "No significant changes planned",
        "score_2": "Limited changes to existing products/services or moderate expansion",
        "score_3": "New business lines, significant product launches, major technology-enabled expansion or strategic transformation",
    },
    {
        "param_number": 3,
        "parameter": "Significant change in management / key personnel",
        "weight_pct": "15%",
        "score_1": "Stable management and key personnel; no significant vacancies",
        "score_2": "Limited changes in key personnel or manageable resource gaps",
        "score_3": "Significant management turnover, critical vacancies, loss of key specialists or major organisational restructuring",
    },
    {
        "param_number": 6,
        "parameter": "Industry trends and environmental factors",
        "weight_pct": "15%",
        "score_1": "Stable environment with limited relevant external developments",
        "score_2": "Moderate industry changes, emerging threats or regulatory developments",
        "score_3": "Significant industry disruption, emerging cyber threats, material regulatory changes or substantial external dependencies",
    },
    {
        "param_number": 8,
        "parameter": "Volume of business and complexity of activities",
        "weight_pct": "35%",
        "score_1": "Low volume, limited activities and no critical system dependencies",
        "score_2": "Moderate volume, multiple activities and moderate system dependencies",
        "score_3": "High volume, complex activities or critical dependencies involving CBS, UPI, IMPS, digital banking etc.",
    },
    {
        "param_number": 9,
        "parameter": "Substantial performance variations from budget",
        "weight_pct": "10%",
        "score_1": "Variance <=10%",
        "score_2": "Variance above 10% and up to 25%",
        "score_3": "Variance above 25%",
    },
]

TABLE_1B: list[dict[str, Any]] = [
    {
        "param_number": 1,
        "parameter": "Previous internal audit reports and compliance",
        "weight_pct": "35%",
        "score_1": "Zero Critical/High open OBS; zero repeat findings; CHK failure below 5%",
        "score_2": "1-2 High OBS open within 90 days; zero Critical OBS; CHK failure 5%-15%",
        "score_3": "Any Critical OBS OR 3 or more High OBS OR any repeat OBS OR CHK failure above 15%",
    },
    {
        "param_number": 4,
        "parameter": "Results of latest regulatory examination report",
        "weight_pct": "30%",
        "score_1": "Zero open RBI observations applicable to the entity",
        "score_2": "1-2 minor/procedural observations within closure timelines",
        "score_3": "Any major RBI observation OR any overdue actionable RBI observation",
    },
    {
        "param_number": 5,
        "parameter": "Reports of external auditors",
        "weight_pct": "20%",
        "score_1": "Zero open High-severity external audit observations",
        "score_2": "1-2 Medium-severity observations within closure timelines",
        "score_3": "Any High-severity observation OR overdue actionable Concurrent/IS/Cyber audit observation",
    },
    {
        "param_number": 7,
        "parameter": "Time elapsed since last audit",
        "weight_pct": "15%",
        "score_1": "12 months or less",
        "score_2": "More than 12 months and up to 24 months",
        "score_3": "More than 24 months or never audited",
    },
]


def fy_start_year(fy_label: str) -> int:
    """Parse 'FY 2728' -> 2027, verifying consecutive YY and ZZ years."""
    s = (fy_label or "").strip().upper()
    if s.startswith("FY"):
        digits = s[2:].strip()
        if len(digits) == 4 and digits.isdigit():
            yy = int(digits[:2])
            zz = int(digits[2:])
            if zz == (yy + 1) % 100:
                return 2000 + yy
    raise ValueError(f"Invalid FY label '{fy_label}'. Expected consecutive 'FY YYZZ' (e.g. 'FY 2627').")


def fy_code(start_year: int) -> str:
    return f"{start_year % 100:02d}{(start_year + 1) % 100:02d}"


def entity_id_for(discovery_fy: str, seq: int) -> str:
    return f"ENT-{fy_code(fy_start_year(discovery_fy))}-{seq:09d}"


def projected_plan_id_for(active_fy: str, seq: int) -> str:
    """Return projected audit ID (`AUD-YYZZ-#########`) matching `ENT` sequence parity."""
    return f"AUD-{fy_code(fy_start_year(active_fy))}-{seq:09d}"


def edate(d: date, months: int) -> date:
    """Excel EDATE(date, months) semantics."""
    month_idx = (d.month - 1) + months
    year = d.year + month_idx // 12
    month = month_idx % 12 + 1
    day = min(d.day, calendar.monthrange(year, month)[1])
    return date(year, month, day)


def fmt_date(d: date) -> str:
    """Exact Excel format dd-mmm-yyyy (e.g. '01-Apr-2026')."""
    return d.strftime("%d-%b-%Y")


def _parse_dd_mmm_yyyy(s: str) -> date | None:
    try:
        return datetime.strptime(s.strip(), "%d-%b-%Y").date()
    except ValueError:
        return None


def quarter_start_date(fy_year: int, qtr: str) -> date:
    """Exact v10 quarter anchor dates: Q1=01-Apr-Y, Q2=01-Jul-Y, Q3=01-Oct-Y, Q4=01-Jan-(Y+1)."""
    q = (qtr or "").strip().upper()
    if q == "Q1":
        return date(fy_year, 4, 1)
    if q == "Q2":
        return date(fy_year, 7, 1)
    if q == "Q3":
        return date(fy_year, 10, 1)
    if q == "Q4":
        return date(fy_year + 1, 1, 1)
    raise ValueError(f"Invalid quarter '{qtr}'. Must be one of {QUARTER_OPTIONS}.")


def default_methodology_config() -> dict[str, Any]:
    """Return a mutable copy of the default RBI v10-FINAL methodology config."""
    return {
        "table_1a": [
            {**r, "weight_num": str(q2(Decimal(r["weight_pct"].rstrip("%"))))}
            for r in copy.deepcopy(TABLE_1A)
        ],
        "table_1b": [
            {**r, "weight_num": str(q2(Decimal(r["weight_pct"].rstrip("%"))))}
            for r in copy.deepcopy(TABLE_1B)
        ],
        "cutoff_low_max": "1.66",
        "cutoff_medium_max": "2.33",
        "matrix_cells": {
            "Cell A": {"inherent": "H", "control": "L", "code": "H", "label": "High Risk (H)", "cycle_months": 12},
            "Cell B": {"inherent": "H", "control": "M", "code": "VH", "label": "Very High Risk (VH)", "cycle_months": 12},
            "Cell C": {"inherent": "H", "control": "H", "code": "EH", "label": "Extremely High Risk (EH)", "cycle_months": 12},
            "Cell D": {"inherent": "M", "control": "L", "code": "M", "label": "Medium Risk (M)", "cycle_months": 24},
            "Cell E": {"inherent": "M", "control": "M", "code": "H", "label": "High Risk (H)", "cycle_months": 12},
            "Cell F": {"inherent": "M", "control": "H", "code": "VH", "label": "Very High Risk (VH)", "cycle_months": 12},
            "Cell G": {"inherent": "L", "control": "L", "code": "L", "label": "Low Risk (L)", "cycle_months": 36},
            "Cell H": {"inherent": "L", "control": "M", "code": "M", "label": "Medium Risk (M)", "cycle_months": 24},
            "Cell I": {"inherent": "L", "control": "H", "code": "H", "label": "High Risk (H)", "cycle_months": 12},
        },
    }


def _fmt_weight_pct(val: Decimal) -> str:
    q = q2(val)
    if q == q.to_integral_value():
        return f"{int(q)}%"
    return f"{q.normalize()}%"


def _build_score_ranges(low_max: Decimal, med_max: Decimal) -> list[dict[str, str]]:
    lo = q2(low_max)
    med = q2(med_max)
    m_start = q2(lo + TWO_DP)
    h_start = q2(med + TWO_DP)
    return [
        {"range": f"1.00 - {lo:.2f}", "rating": "Low (L)", "code": "L"},
        {"range": f"{m_start:.2f} - {med:.2f}", "rating": "Medium (M)", "code": "M"},
        {"range": f"{h_start:.2f} - 3.00", "rating": "High (H)", "code": "H"},
    ]


def _build_matrix_rows(matrix_cells: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for row_def in MATRIX_GRID_ROWS:
        cells = []
        for ck in row_def["keys"]:
            mc = matrix_cells[ck]
            cells.append({
                "cell": ck,
                "label": mc["label"],
                "code": mc["code"],
                "cycle_months": int(mc["cycle_months"]),
                "cycle": f"{int(mc['cycle_months'])} Months",
            })
        out.append({"inherent": row_def["row_label"], "cells": cells})
    return out


def v10_rating(
    score: Decimal,
    cutoff_low_max: Decimal | None = None,
    cutoff_medium_max: Decimal | None = None,
) -> str:
    lo = q2(cutoff_low_max) if cutoff_low_max is not None else Decimal("1.66")
    med = q2(cutoff_medium_max) if cutoff_medium_max is not None else Decimal("2.33")
    if lo >= med:
        raise ValueError(f"Invalid cutoffs: low_max ({lo}) must be strictly less than medium_max ({med}).")
    return rating_from_numeric_score(score, cutoff_low_max=lo, cutoff_medium_max=med)


def _safe_prior_str(prior_raw: str | None) -> str:
    if prior_raw is None or str(prior_raw).strip() == "":
        return ""
    try:
        return f"{q2(Decimal(str(prior_raw).strip())):.2f}"
    except (InvalidOperation, ValueError, TypeError):
        return ""


def v10_trend(curr: Decimal, prior_raw: str | None) -> str:
    """Compute trend label safely against prior score (blank/invalid -> 'New / Baseline')."""
    if prior_raw is None or str(prior_raw).strip() == "":
        return "New / Baseline"
    try:
        prev = q2(Decimal(str(prior_raw).strip()))
    except (InvalidOperation, ValueError, TypeError):
        return "New / Baseline"
    c = q2(curr)
    if c > prev:
        return "Increasing"
    if c < prev:
        return "Decreasing"
    return "Stable"


def v10_weighted_score(scores: dict[int, int], weights: dict[int, Decimal]) -> Decimal:
    """Reuse `rbia_engine.compute_weighted_axis_score` after validating weights sum to 100.00."""
    entries = [(int(scores[pnum]), wt) for pnum, wt in weights.items()]
    return compute_weighted_axis_score(entries)


def v10_escalation_text(
    composite: str,
    inh_trend: str,
    ctl_trend: str,
    matrix_letter: str = "C",
) -> tuple[bool, str]:
    """Return escalation flag and label dynamically using the actual matrix cell letter."""
    if composite == "EH":
        return False, f"Cell {matrix_letter} - Immediate Audit & Top Mgmt Monitoring"
    if composite == "VH" and (
        inh_trend.upper() == "INCREASING" or ctl_trend.upper() == "INCREASING"
    ):
        return True, f"ESCALATED: Treat as Cell {matrix_letter} Urgency (100% Testing)"
    return False, "Standard Matrix Treatment"


def v10_sampling_text(composite: str, escalated: bool) -> str:
    """Return sampling & man-day rule text for the composite rating."""
    if composite == "EH" or (composite == "VH" and escalated):
        return "100% Testing | 1.50x Base Man-Days"
    if composite == "VH":
        return "25% Sample (Min 30, Max 100) | 1.25x Base Man-Days"
    if composite == "H":
        return "15% Sample (Min 25, Max 60) | 1.00x Base Man-Days"
    if composite == "M":
        return "10% Sample (Min 15, Max 40) | 0.85x Base Man-Days"
    return "5% Sample + Surprise Check | 0.70x Base Man-Days"


def cycle_rule_note(active_fy: str) -> str:
    return (
        f"{active_fy} Active: Repeats every 6 yrs "
        "(Yr1:12 | Yr2:12+24 | Yr3:12+36 | Yr4:12+24 | Yr5:12 | Yr6:12+24+36) "
        "per entity Discovery FY & Ledger status."
    )


def compute_base_ledger_period(
    discovery_year: int,
    cycle_months: int,
    qtr: str,
    target_year: int,
    *,
    is_baseline: bool | None = None,
) -> str:
    """Compute base ledger review period without status override."""
    offset = target_year - discovery_year
    if offset < 0:
        return "—"
    due = (
        cycle_months in (3, 6, 9, 12)
        or (cycle_months == 24 and offset % 2 == 1)
        or (cycle_months == 36 and offset % 3 == 2)
    )
    if not due:
        return "—"

    disc_start = date(discovery_year, 4, 1)
    if cycle_months in (3, 6, 9):
        fy_start = date(target_year, 4, 1)
        fy_end = date(target_year + 1, 3, 31)
        p_start = max(disc_start, fy_start) if not (is_baseline if is_baseline is not None else (discovery_year == FY_START_YEARS[0])) else fy_start
        return f"{fmt_date(p_start)} to {fmt_date(fy_end)}"
    q_start = quarter_start_date(target_year, qtr)
    p_end = q_start - timedelta(days=1)
    baseline = is_baseline if is_baseline is not None else (discovery_year == FY_START_YEARS[0])
    if baseline:
        p_start = edate(q_start, -cycle_months)
        return f"{fmt_date(p_start)} to {fmt_date(p_end)}"

    if p_end < disc_start:
        stub_end = edate(q_start, 3) - timedelta(days=1)
        return f"{fmt_date(disc_start)} to {fmt_date(stub_end)}"

    p_start = max(disc_start, edate(q_start, -cycle_months))
    return f"{fmt_date(p_start)} to {fmt_date(p_end)}"


def compute_ledger_row(
    discovery_year: int,
    cycle_months: int,
    qtr: str,
    active_fy: str | None = None,
    execution_status: str | None = None,
    *,
    status_by_fy: dict[str, str] | None = None,
    is_baseline: bool | None = None,
    disable_date: date | None = None,
) -> dict[str, str]:
    """Compute all 12 FY cells (FY 2627..FY 3738) preserving Completed & Deferred gap-free across ALL FYs."""
    by_fy: dict[str, str] = {k: str(v).strip() for k, v in (status_by_fy or {}).items()}
    if status_by_fy is None and active_fy and execution_status:
        st = execution_status.strip()
        if st in LEDGER_STATUS_OPTIONS:
            by_fy[active_fy] = st

    cells: dict[str, str] = {}
    prev_cell = "—"
    prev_fy_status = "Planned"
    last_carried_end: date | None = None

    for fy_label, y in zip(FY_OPTIONS, FY_START_YEARS, strict=True):
        # Sunset rule: FYs starting strictly after disable_date show no future scheduled audit
        if disable_date is not None and date(y, 4, 1) > disable_date:
            cells[fy_label] = "—"
            prev_cell = "—"
            prev_fy_status = "Planned"
            continue

        base = compute_base_ledger_period(discovery_year, cycle_months, qtr, y, is_baseline=is_baseline)
        this_status = by_fy.get(fy_label, "Planned")

        if prev_fy_status == "Deferred" and prev_cell != "—" and not prev_cell.startswith("Completed"):
            prev_clean = prev_cell.replace("CARRIED FORWARD: ", "")
            prev_start_str = prev_clean.split(" to ", 1)[0]
            carry_end = date(y, 3, 31)
            carried = f"CARRIED FORWARD: {prev_start_str} to {fmt_date(carry_end)}"
            cell_val = f"Completed ({carried})" if this_status == "Completed" else carried
            last_carried_end = carry_end
        elif base != "—":
            # Prevent overlap/gap on the very next scheduled period after a carried-forward audit
            if last_carried_end is not None and " to " in base:
                base_end = _parse_dd_mmm_yyyy(base.split(" to ", 1)[1])
                if base_end is not None and base_end > last_carried_end:
                    base = f"{fmt_date(last_carried_end + timedelta(days=1))} to {fmt_date(base_end)}"
                last_carried_end = None
            elif last_carried_end is not None:
                last_carried_end = None
            cell_val = f"Completed ({base})" if this_status == "Completed" else base
        else:
            cell_val = base

        cells[fy_label] = cell_val
        prev_cell = cell_val
        prev_fy_status = this_status

    return cells


def compute_v10_workbook(
    rows: list[dict[str, Any]],
    active_fy: str = DEFAULT_ACTIVE_FY,
    config: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Compute all 4 v10 workbook sheets from live entity rows and dynamic methodology config."""
    if active_fy not in FY_OPTIONS:
        raise ValueError(f"Invalid active_fy '{active_fy}'. Must be one of {FY_OPTIONS[0]}..{FY_OPTIONS[-1]}.")
    active_year = fy_start_year(active_fy)

    cfg = config if config is not None else default_methodology_config()
    t1a = cfg["table_1a"]
    t1b = cfg["table_1b"]
    low_max = q2(Decimal(str(cfg["cutoff_low_max"])))
    med_max = q2(Decimal(str(cfg["cutoff_medium_max"])))
    matrix_cells = cfg["matrix_cells"]

    inh_weights = {int(r["param_number"]): q2(Decimal(str(r["weight_num"]))) for r in t1a}
    ctl_weights = {int(r["param_number"]): q2(Decimal(str(r["weight_num"]))) for r in t1b}
    inh_sum = q2(sum(inh_weights.values(), Decimal("0.00")))
    ctl_sum = q2(sum(ctl_weights.values(), Decimal("0.00")))
    if inh_sum != HUNDRED:
        raise ValueError(f"Table 1A (Inherent) weights must sum to 100.00%; got {inh_sum}%.")
    if ctl_sum != HUNDRED:
        raise ValueError(f"Table 1B (Control) weights must sum to 100.00%; got {ctl_sum}%.")

    if not (Decimal("1.00") <= low_max < med_max < Decimal("3.00")):
        raise ValueError(f"Invalid cutoffs: require 1.00 <= low_max ({low_max}) < medium_max ({med_max}) < 3.00.")

    pair_to_cell: dict[tuple[str, str], tuple[str, str, int]] = {}
    for ck, mc in matrix_cells.items():
        pair = (str(mc["inherent"]), str(mc["control"]))
        cycle_m = int(mc["cycle_months"])
        if cycle_m <= 0:
            raise ValueError(f"{ck}: cycle_months must be positive; got {cycle_m}.")
        if pair in pair_to_cell:
            raise ValueError(f"Duplicate matrix mapping for (inherent={pair[0]}, control={pair[1]}) in {ck}.")
        pair_to_cell[pair] = (ck.replace("Cell ", ""), str(mc["code"]), cycle_m)

    universe_out: list[dict[str, Any]] = []
    ledger_out: list[dict[str, Any]] = []
    annual_plan_out: list[dict[str, Any]] = []

    rating_counts = {"EH": 0, "VH": 0, "H": 0, "M": 0, "L": 0}
    fy_counts: dict[str, int] = {}
    aap_seq_counter = 0

    for raw in rows:
        seq = int(raw["seq"])
        disc_fy = str(raw.get("discovery_fy") or FY_OPTIONS[0]).strip().upper()
        disc_year = fy_start_year(disc_fy)
        ent_id = str(raw.get("entity_id") or entity_id_for(disc_fy, seq)).strip().upper()
        entity_name = str(raw["entity_name"]).strip()
        target_qtr = str(raw.get("target_qtr") or "Q1").strip().upper()
        if target_qtr not in QUARTER_OPTIONS:
            raise ValueError(f"Invalid target_qtr '{target_qtr}' for {ent_id}. Must be one of {QUARTER_OPTIONS}.")
        exec_status = str(raw.get("execution_status") or "Planned").strip()
        if exec_status not in LEDGER_STATUS_OPTIONS:
            exec_status = "Planned"

        inh_scores = {p: int(raw[f"p{p}"]) for p in (8, 2, 6, 3, 9)}
        ctl_scores = {p: int(raw[f"p{p}"]) for p in (1, 4, 5, 7)}

        inh_score = v10_weighted_score(inh_scores, inh_weights)
        ctl_score = v10_weighted_score(ctl_scores, ctl_weights)
        inh_rating = v10_rating(inh_score, cutoff_low_max=low_max, cutoff_medium_max=med_max)
        ctl_rating = v10_rating(ctl_score, cutoff_low_max=low_max, cutoff_medium_max=med_max)

        prior_inh = raw.get("prior_inh")
        prior_ctl = raw.get("prior_ctl")
        inh_trend = v10_trend(inh_score, prior_inh)
        ctl_trend = v10_trend(ctl_score, prior_ctl)

        cell_letter, composite, cycle_months = pair_to_cell.get(
            (inh_rating, ctl_rating),
            RISK_EXPOSURE_MATRIX[(inh_rating, ctl_rating)],
        )
        escalated, esc_label = v10_escalation_text(
            composite,
            inh_trend,
            ctl_trend,
            matrix_letter=cell_letter,
        )
        sampling_rule = v10_sampling_text(composite, escalated)
        next_qtr = target_qtr

        status_by_fy = raw.get("status_by_fy") if isinstance(raw.get("status_by_fy"), dict) else None
        is_baseline = raw.get("is_baseline") if isinstance(raw.get("is_baseline"), bool) else None
        raw_disable = raw.get("disable_date")
        disable_dt: date | None = None
        if isinstance(raw_disable, date):
            disable_dt = raw_disable
        elif isinstance(raw_disable, str) and raw_disable.strip():
            try:
                disable_dt = date.fromisoformat(raw_disable.strip()[:10])
            except ValueError:
                disable_dt = None
        disable_iso = disable_dt.isoformat() if disable_dt else None
        is_sunset_in_active_fy = disable_dt is not None and date(active_year, 4, 1) > disable_dt

        ledger_cells = compute_ledger_row(
            disc_year,
            cycle_months,
            next_qtr,
            active_fy,
            exec_status,
            status_by_fy=status_by_fy,
            is_baseline=is_baseline,
            disable_date=disable_dt,
        )
        active_cell = ledger_cells[active_fy]
        is_due = (not is_sunset_in_active_fy) and active_cell != "—" and not active_cell.startswith("Completed")

        aap_seq: int | None = None
        if is_due:
            aap_seq_counter += 1
            aap_seq = aap_seq_counter
            sched_qtr = "Q1" if active_cell.startswith("CARRIED FORWARD") else next_qtr
            guidance = (
                f"{sampling_rule} [CELL {cell_letter} URGENCY]"
                if (composite == "EH" or escalated)
                else sampling_rule
            )
            annual_plan_out.append({
                "aap_seq": aap_seq,
                "audit_id": str(raw.get("audit_id") or projected_plan_id_for(active_fy, seq)).strip().upper(),
                "entity_id": ent_id,
                "entity_name": entity_name,
                "scheduled_quarter": sched_qtr,
                "review_period": active_cell,
                "cycle_months": cycle_months,
                "cycle_label": f"{cycle_months} Months",
                "composite_rating": composite,
                "escalated": composite == "EH" or escalated,
                "guidance": guidance,
                "execution_status": exec_status,
            })

        rating_counts[composite] = rating_counts.get(composite, 0) + 1
        fy_counts[disc_fy] = fy_counts.get(disc_fy, 0) + 1

        universe_out.append({
            "seq": seq,
            "entity_id": ent_id,
            "entity_name": entity_name,
            "discovery_fy": disc_fy,
            "composite_rating": composite,
            "cycle_months": cycle_months,
            "cycle_label": f"{cycle_months} Months",
            "p8": inh_scores[8],
            "p2": inh_scores[2],
            "p6": inh_scores[6],
            "p3": inh_scores[3],
            "p9": inh_scores[9],
            "inherent_score": f"{inh_score:.2f}",
            "inherent_rating": inh_rating,
            "prior_inh": _safe_prior_str(prior_inh),
            "inherent_trend": inh_trend,
            "p1": ctl_scores[1],
            "p4": ctl_scores[4],
            "p5": ctl_scores[5],
            "p7": ctl_scores[7],
            "control_score": f"{ctl_score:.2f}",
            "control_rating": ctl_rating,
            "prior_ctl": _safe_prior_str(prior_ctl),
            "control_trend": ctl_trend,
            "matrix_cell": f"Cell {cell_letter}",
            "matrix_letter": cell_letter,
            "escalated": escalated,
            "escalation_label": esc_label,
            "target_qtr": target_qtr,
            "next_qtr": next_qtr,
            "sampling_rule": sampling_rule,
            "aap_seq": aap_seq,
            "audit_id": str(raw["audit_id"]).strip().upper() if raw.get("audit_id") else None,
            "execution_status": exec_status,
            "active_fy_period": active_cell,
            "disable_date": disable_iso,
            "disable_reason": raw.get("disable_reason"),
            "entry_date": str(raw["entry_date"]).strip() if raw.get("entry_date") else None,
            "lifecycle_remarks": str(raw["lifecycle_remarks"]).strip() if raw.get("lifecycle_remarks") else None,
            "is_sunset": is_sunset_in_active_fy,
            "lifecycle_status": (
                "Future (Post Plan FY)"
                if disc_year > active_year
                else ("Sunset / Excluded" if is_sunset_in_active_fy else "Active")
            ),
            "eligible_for_plan": (not is_sunset_in_active_fy) and disc_year <= active_year,
        })

        cell_statuses = {
            fy_lbl: (
                "Sunset"
                if (disable_dt is not None and date(fy_start_year(fy_lbl), 4, 1) > disable_dt)
                else (
                    status_by_fy.get(fy_lbl)
                    if (status_by_fy and fy_lbl in status_by_fy)
                    else (exec_status if fy_lbl == active_fy else "Planned")
                )
            )
            for fy_lbl in FY_OPTIONS
        }
        ledger_out.append({
            "seq": seq,
            "entity_id": ent_id,
            "entity_name": entity_name,
            "discovery_fy": disc_fy,
            "cycle_months": cycle_months,
            "cycle_qtr": f"{cycle_months}M | {next_qtr}",
            "cells": ledger_cells,
            "cell_statuses": cell_statuses,
            "execution_status": "Sunset" if is_sunset_in_active_fy else exec_status,
            "disable_date": disable_iso,
            "is_sunset": is_sunset_in_active_fy,
        })

    from app.core.v13_engine import compute_generator_kpis

    return {
        "active_fy": active_fy,
        "active_start_year": active_year,
        "fy_options": FY_OPTIONS,
        "score_options": list(SCORE_OPTIONS),
        "quarter_options": list(QUARTER_OPTIONS),
        "status_options": list(LEDGER_STATUS_OPTIONS),
        "cycle_options": list(CYCLE_OPTIONS),
        "v13_kpis": compute_generator_kpis(universe_out, annual_plan_out, active_fy, active_year),
        "rating_labels": RATING_LABELS,
        "matrix_grid": MATRIX_GRID_ROWS,
        "universe": universe_out,
        "methodology": {
            "table_1a": [
                {**r, "weight_pct": _fmt_weight_pct(Decimal(str(r["weight_num"])))}
                for r in t1a
            ],
            "table_1b": [
                {**r, "weight_pct": _fmt_weight_pct(Decimal(str(r["weight_num"])))}
                for r in t1b
            ],
            "cutoff_low_max": f"{low_max:.2f}",
            "cutoff_medium_max": f"{med_max:.2f}",
            "score_ranges": _build_score_ranges(low_max, med_max),
            "matrix_rows": _build_matrix_rows(matrix_cells),
            "matrix_cells": matrix_cells,
            "active_fy": active_fy,
            "active_start_year": active_year,
            "cycle_rule_note": cycle_rule_note(active_fy),
            "summary": {
                "rating_counts": rating_counts,
                "total_entities": len(universe_out),
                "fy_counts": fy_counts,
                "active_plan_due": len(annual_plan_out),
            },
        },
        "annual_plan": {
            "active_fy": active_fy,
            "period_label": f"Apr {active_year} to Mar {active_year + 1}",
            "total_due": len(annual_plan_out),
            "cycle_rule_note": cycle_rule_note(active_fy),
            "rows": annual_plan_out,
        },
        "ledger": {
            "active_fy": active_fy,
            "fy_options": FY_OPTIONS,
            "rows": ledger_out,
        },
    }
