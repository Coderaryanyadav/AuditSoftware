"""Phase 5 Residual Risk Lock, Strictly H/M/L Ratings, Parent-Child Roll-Up & 100-Point Rating."""
from __future__ import annotations

from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from typing import Iterable

TWO_DP = Decimal("0.01")
VALID_RATINGS = frozenset({"H", "M", "L"})


def validate_severity_hml(severity: str) -> str:
    """Strictly 3-level ratings: H, M, L. Zero 'Critical' tier allowed."""
    val = severity.strip().upper()
    if val not in VALID_RATINGS:
        raise ValueError(f"Invalid rating '{severity}'. Strictly H, M, or L are permitted (no Critical tier).")
    return val


def validate_residual_risk_change(
    *,
    inherent_risk_score: int,
    new_residual_risk_score: int,
    has_failed_chk: bool,
    has_open_obs: bool,
) -> None:
    """Hard Anti-Override Lock: cannot lower residual below inherent while CHK FAIL or OBS open."""
    if new_residual_risk_score < inherent_risk_score and (has_failed_chk or has_open_obs):
        raise ValueError(
            "Residual risk cannot be lowered below inherent risk while a linked CHK is FAIL or an OBS is open."
        )


def validate_observation_closure(child_actions: Iterable[dict]) -> None:
    """100% Roll-Up Lock: Parent OBS cannot close until every child ACT is VERIFIED_CLOSED with workpaper."""
    actions = list(child_actions)
    for act in actions:
        status = str(act.get("status", ""))
        wp = act.get("closure_workpaper_url")
        if status != "VERIFIED_CLOSED" or not wp:
            raise ValueError(
                "Parent OBS cannot move to VERIFIED_CLOSED until 100% of child ACT records are VERIFIED_CLOSED with closure_workpaper_url."
            )


def calculate_parent_due_date(child_actions: Iterable[dict]) -> date | None:
    open_dates = [
        act["target_date"]
        for act in child_actions
        if act.get("status") != "VERIFIED_CLOSED" and act.get("target_date") is not None
    ]
    return max(open_dates) if open_dates else None


def compute_100_point_audit_rating(
    *,
    high_obs_count: int = 0,
    medium_obs_count: int = 0,
    low_obs_count: int = 0,
    repeat_obs_count: int = 0,
    chk_failure_rate_pct: Decimal = Decimal("0.00"),
) -> dict:
    """Pure-Decimal 100.00-point Control Health Score with anti-dilution guardrail caps."""
    score = Decimal("100.00")
    score -= Decimal(high_obs_count) * Decimal("15.00")
    score -= Decimal(medium_obs_count) * Decimal("5.00")
    score -= Decimal(low_obs_count) * Decimal("1.00")
    score -= Decimal(repeat_obs_count) * Decimal("5.00")
    score -= Decimal(str(chk_failure_rate_pct)) * Decimal("0.50")

    if score < Decimal("0.00"):
        score = Decimal("0.00")
    score = score.quantize(TWO_DP, rounding=ROUND_HALF_UP)

    if score >= Decimal("80.00"):
        rating = "L"  # Low Risk / Satisfactory
    elif score >= Decimal("60.00"):
        rating = "M"  # Medium Risk / Needs Improvement
    else:
        rating = "H"  # High Risk / Unsatisfactory

    # Anti-dilution guardrail: >=1 High OBS prevents rating from being L (Low Risk)
    if high_obs_count >= 1 and rating == "L":
        rating = "M"
    if high_obs_count >= 2:
        rating = "H"

    return {
        "control_health_score": score,
        "report_rating": rating,
    }
