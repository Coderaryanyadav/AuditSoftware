"""Phase 5 Residual Risk Lock, Strictly H/M/L Ratings, Parent-Child Roll-Up & 100-Point Rating."""
from __future__ import annotations

from collections.abc import Iterable
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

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
    if not actions:
        raise ValueError(
            "Parent OBS cannot move to VERIFIED_CLOSED without at least one child ACT record closed with closure_workpaper_url."
        )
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
    deductions: dict[str, Decimal] | None = None,
) -> dict:
    """Pure-Decimal 100.00-point Control Health Score with anti-dilution guardrail caps."""
    if high_obs_count < 0 or medium_obs_count < 0 or low_obs_count < 0 or repeat_obs_count < 0:
        raise ValueError("Observation counts cannot be negative.")
    chk_fail = Decimal(str(chk_failure_rate_pct))
    if not chk_fail.is_finite() or chk_fail < Decimal("0.00") or chk_fail > Decimal("100.00"):
        raise ValueError("chk_failure_rate_pct must be a finite decimal between 0.00 and 100.00.")
    d = {"high": Decimal("15.00"), "medium": Decimal("5.00"), "low": Decimal("1.00"),
         "repeat": Decimal("5.00"), "chk": Decimal("0.50"), "cap": Decimal("69.99"), **(deductions or {})}
    score = Decimal("100.00")
    score -= Decimal(high_obs_count) * d["high"]
    score -= Decimal(medium_obs_count) * d["medium"]
    score -= Decimal(low_obs_count) * d["low"]
    score -= Decimal(repeat_obs_count) * d["repeat"]
    score -= min(chk_fail * d["chk"], Decimal("25.00"))

    score = max(score, Decimal("0.00"))
    # Anti-dilution guardrail: apply cap BEFORE deriving H/M/L rating so score & tier always agree
    if high_obs_count >= 1:
        score = min(score, d["cap"])
    score = score.quantize(TWO_DP, rounding=ROUND_HALF_UP)

    if score >= Decimal("80.00"):
        rating = "L"  # Low Risk / Satisfactory
    elif score >= Decimal("60.00"):
        rating = "M"  # Medium Risk / Needs Improvement
    else:
        rating = "H"  # High Risk / Unsatisfactory

    if high_obs_count >= 1 and rating == "L":
        rating = "M"
    if high_obs_count >= 2:
        rating = "H"

    return {
        "control_health_score": score,
        "report_rating": rating,
    }
