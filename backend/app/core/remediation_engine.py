"""Phase 5 Residual Risk Lock, Strictly H/M/L Ratings, Parent-Child Roll-Up & 100-Point Rating."""
from __future__ import annotations

from collections.abc import Iterable
from datetime import date
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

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
    if not (1 <= inherent_risk_score <= 9) or not (1 <= new_residual_risk_score <= 9):
        raise ValueError("Risk matrix scores must be integers strictly between 1 and 9.")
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


def _safe_nonneg_decimal(value: object, label: str) -> Decimal:
    try:
        dec = Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError) as exc:
        raise ValueError(f"Invalid decimal for {label}: {value!r}") from exc
    if not dec.is_finite() or dec < Decimal("0.00"):
        raise ValueError(f"{label} must be a finite non-negative Decimal; got {value!r}.")
    return dec


def compute_100_point_audit_rating(
    *,
    high_obs_count: int = 0,
    medium_obs_count: int = 0,
    low_obs_count: int = 0,
    repeat_obs_count: int = 0,
    chk_failure_rate_pct: Decimal = Decimal("0.00"),
    deductions: dict[str, Decimal | None] | None = None,
) -> dict:
    """Pure-Decimal 100.00-point Control Health Score with anti-dilution guardrail caps."""
    if high_obs_count < 0 or medium_obs_count < 0 or low_obs_count < 0 or repeat_obs_count < 0:
        raise ValueError("Observation counts cannot be negative.")
    total_obs = high_obs_count + medium_obs_count + low_obs_count
    if repeat_obs_count > total_obs:
        raise ValueError("repeat_obs_count cannot exceed total observation count.")
    chk_fail = _safe_nonneg_decimal(chk_failure_rate_pct, "chk_failure_rate_pct")
    if chk_fail > Decimal("100.00"):
        raise ValueError("chk_failure_rate_pct must be between 0.00 and 100.00.")
    defaults: dict[str, Decimal] = {
        "high": Decimal("15.00"),
        "medium": Decimal("5.00"),
        "low": Decimal("1.00"),
        "repeat": Decimal("5.00"),
        "chk": Decimal("0.50"),
        "cap": Decimal("69.99"),
    }
    d: dict[str, Decimal] = {}
    for k, default_val in defaults.items():
        override = (deductions or {}).get(k)
        d[k] = default_val if override is None else _safe_nonneg_decimal(override, f"deductions[{k}]")
    if d["cap"] > Decimal("100.00"):
        raise ValueError("high_obs_anti_dilution_cap cannot exceed 100.00.")

    score = Decimal("100.00")
    score -= Decimal(high_obs_count) * d["high"]
    score -= Decimal(medium_obs_count) * d["medium"]
    score -= Decimal(low_obs_count) * d["low"]
    score -= Decimal(repeat_obs_count) * d["repeat"]
    score -= min(chk_fail * d["chk"], Decimal("25.00"))

    score = max(score, Decimal("0.00"))
    # Anti-dilution guardrails: cap score BEFORE deriving H/M/L rating so score & tier always agree
    if high_obs_count >= 1:
        score = min(score, d["cap"])
    if high_obs_count >= 2:
        score = min(score, Decimal("59.99"))
    score = score.quantize(TWO_DP, rounding=ROUND_HALF_UP)

    if score >= Decimal("80.00"):
        rating = "L"  # Low Risk / Satisfactory
    elif score >= Decimal("60.00"):
        rating = "M"  # Medium Risk / Needs Improvement
    else:
        rating = "H"  # High Risk / Unsatisfactory

    return {
        "control_health_score": score,
        "report_rating": rating,
    }
