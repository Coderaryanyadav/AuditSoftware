"""Pure-Decimal RBI SFB Directions 2026 RBIA Risk Exposure Engine (Para 51J, 51K, 18(3), 22)."""
from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

TWO_DP = Decimal("0.01")
HUNDRED = Decimal("100.00")

# Axis cutoff boundaries (strictly inclusive Decimal bands)
AXIS_CUTOFFS = (
    (Decimal("1.00"), Decimal("1.66"), "L"),
    (Decimal("1.67"), Decimal("2.33"), "M"),
    (Decimal("2.34"), Decimal("3.00"), "H"),
)

# 9 mandatory RBI Paragraph 22 parameter definitions (BLANK weightages on Day 1)
RBI_PARA_22_PARAMETERS: list[dict] = [
    {
        "param_number": 1,
        "parameter_name": "Previous internal audit reports & compliance",
        "rbi_reference": "Para 22(1)",
        "default_axis": "CONTROL",
        "default_scoring_mode": "QUANTITATIVE_BAND",
    },
    {
        "param_number": 2,
        "parameter_name": "Proposed changes in business lines / focus",
        "rbi_reference": "Para 22(2)",
        "default_axis": "INHERENT",
        "default_scoring_mode": "BINARY_CHECKLIST",
    },
    {
        "param_number": 3,
        "parameter_name": "Significant change in management / key personnel",
        "rbi_reference": "Para 22(3)",
        "default_axis": "INHERENT",
        "default_scoring_mode": "BINARY_CHECKLIST",
    },
    {
        "param_number": 4,
        "parameter_name": "Results of latest regulatory examination report",
        "rbi_reference": "Para 22(4)",
        "default_axis": "CONTROL",
        "default_scoring_mode": "BINARY_CHECKLIST",
    },
    {
        "param_number": 5,
        "parameter_name": "Reports of external auditors",
        "rbi_reference": "Para 22(5)",
        "default_axis": "CONTROL",
        "default_scoring_mode": "BINARY_CHECKLIST",
    },
    {
        "param_number": 6,
        "parameter_name": "Industry trends & environmental factors",
        "rbi_reference": "Para 22(6)",
        "default_axis": "INHERENT",
        "default_scoring_mode": "BINARY_CHECKLIST",
    },
    {
        "param_number": 7,
        "parameter_name": "Time elapsed since last audit",
        "rbi_reference": "Para 22(7)",
        "default_axis": "CONTROL",
        "default_scoring_mode": "QUANTITATIVE_BAND",
    },
    {
        "param_number": 8,
        "parameter_name": "Volume of business & complexity of activities",
        "rbi_reference": "Para 22(8)",
        "default_axis": "INHERENT",
        "default_scoring_mode": "QUANTITATIVE_BAND",
    },
    {
        "param_number": 9,
        "parameter_name": "Substantial performance variations from budget",
        "rbi_reference": "Para 22(9)",
        "default_axis": "INHERENT",
        "default_scoring_mode": "QUANTITATIVE_BAND",
    },
]

# Explicit user-triggered "Load SFB Industry Benchmark" weights (Decimal strings)
SFB_INDUSTRY_BENCHMARK_WEIGHTS: dict[int, tuple[str, Decimal]] = {
    8: ("INHERENT", Decimal("35.00")),
    2: ("INHERENT", Decimal("25.00")),
    6: ("INHERENT", Decimal("15.00")),
    3: ("INHERENT", Decimal("15.00")),
    9: ("INHERENT", Decimal("10.00")),
    1: ("CONTROL", Decimal("35.00")),
    4: ("CONTROL", Decimal("30.00")),
    5: ("CONTROL", Decimal("20.00")),
    7: ("CONTROL", Decimal("15.00")),
}

# 3x3 Risk Exposure Matrix: (inherent_rating, control_rating) -> (cell, composite_rating, cycle_months)
RISK_EXPOSURE_MATRIX: dict[tuple[str, str], tuple[str, str, int]] = {
    ("H", "H"): ("C", "EH", 12),
    ("H", "M"): ("B", "VH", 12),
    ("M", "H"): ("F", "VH", 12),
    ("H", "L"): ("A", "H", 12),
    ("M", "M"): ("E", "H", 12),
    ("L", "H"): ("I", "H", 12),
    ("M", "L"): ("D", "M", 24),
    ("L", "M"): ("H", "M", 24),
    ("L", "L"): ("G", "L", 36),
}


def q2(value: Decimal | int | str) -> Decimal:
    try:
        dec = Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError) as exc:
        raise ValueError(f"Invalid decimal value: {value!r}") from exc
    if not dec.is_finite():
        raise ValueError(f"Decimal value must be finite (no NaN/Infinity): {value!r}")
    return dec.quantize(TWO_DP, rounding=ROUND_HALF_UP)


def validate_methodology_weights(params: Iterable[tuple[str, Decimal]]) -> dict:
    """Hard validation: Inherent sum == 100.00 AND Control sum == 100.00."""
    inherent_sum = Decimal("0.00")
    control_sum = Decimal("0.00")
    for axis, weight in params:
        w = q2(weight)
        if w < Decimal("0.00") or w > HUNDRED:
            raise ValueError(f"Weightage {w}% must be between 0.00 and 100.00.")
        if axis == "INHERENT":
            inherent_sum += w
        elif axis == "CONTROL":
            control_sum += w
        elif axis == "SPLIT":
            half = (w / Decimal(2)).quantize(TWO_DP, rounding=ROUND_HALF_UP)
            inherent_sum += half
            control_sum += w - half
        else:
            raise ValueError(f"Unknown methodology axis '{axis}'. Must be INHERENT, CONTROL, or SPLIT.")
    inherent_sum = q2(inherent_sum)
    control_sum = q2(control_sum)
    valid = (inherent_sum == HUNDRED) and (control_sum == HUNDRED)
    return {
        "inherent_sum": inherent_sum,
        "control_sum": control_sum,
        "is_valid": valid,
    }


def score_binary_checklist(answers: Iterable[bool]) -> int:
    """0 Yes = 1, 1 Yes = 2, >=2 Yes = 3."""
    yes_count = sum(1 for a in answers if bool(a))
    if yes_count == 0:
        return 1
    if yes_count == 1:
        return 2
    return 3


def rating_from_numeric_score(
    score: Decimal,
    *,
    cutoff_low_max: Decimal | None = None,
    cutoff_medium_max: Decimal | None = None,
) -> str:
    s = q2(score)
    if s < Decimal("1.00") or s > Decimal("3.00"):
        raise ValueError(f"Numeric risk score {s} is outside valid range [1.00, 3.00].")
    if cutoff_low_max is not None and cutoff_medium_max is not None:
        lo = q2(cutoff_low_max)
        med = q2(cutoff_medium_max)
        if not (Decimal("1.00") <= lo < med < Decimal("3.00")):
            raise ValueError(f"Invalid cutoffs: require 1.00 <= low_max ({lo}) < medium_max ({med}) < 3.00.")
        if s <= lo:
            return "L"
        if s <= med:
            return "M"
        return "H"
    for lo, hi, rating in AXIS_CUTOFFS:
        if lo <= s <= hi:
            return rating
    raise ValueError(f"Numeric risk score {s} is outside valid range [1.00, 3.00].")


def compute_weighted_axis_score(entries: Iterable[tuple[int, Decimal]]) -> Decimal:
    total = Decimal("0.00")
    for score, weight_pct in entries:
        if score not in (1, 2, 3):
            raise ValueError(f"Parameter score must be 1, 2, or 3; got {score}.")
        total += Decimal(score) * (q2(weight_pct) / HUNDRED)
    return q2(total)


def compute_trend(current_score: Decimal, prior_score: Decimal | None) -> str:
    if prior_score is None:
        return "New / Baseline"
    curr = q2(current_score)
    prev = q2(prior_score)
    if curr > prev:
        return "INCREASING"
    if curr < prev:
        return "DECREASING"
    return "STABLE"


@dataclass(frozen=True)
class ExposureResult:
    inherent_score: Decimal
    control_score: Decimal
    inherent_rating: str
    control_rating: str
    matrix_cell: str
    composite_rating: str
    cycle_months: int
    inherent_trend: str
    control_trend: str
    escalated_to_cell_c: bool
    mandatory_100_pct_testing: bool
    plan_tier: str


def evaluate_risk_exposure(
    inherent_entries: Iterable[tuple[int, Decimal]],
    control_entries: Iterable[tuple[int, Decimal]],
    *,
    prior_inherent_score: Decimal | None = None,
    prior_control_score: Decimal | None = None,
    cutoff_low_max: Decimal | None = None,
    cutoff_medium_max: Decimal | None = None,
) -> ExposureResult:
    inh_list = list(inherent_entries)
    ctl_list = list(control_entries)
    inh_w_sum = q2(sum((q2(w) for _, w in inh_list), Decimal("0.00")))
    ctl_w_sum = q2(sum((q2(w) for _, w in ctl_list), Decimal("0.00")))
    if inh_w_sum != HUNDRED or ctl_w_sum != HUNDRED:
        raise ValueError(
            f"Axis weights must each sum to 100.00% (got Inherent={inh_w_sum}%, Control={ctl_w_sum}%)."
        )
    inh_score = compute_weighted_axis_score(inh_list)
    ctl_score = compute_weighted_axis_score(ctl_list)
    cutoffs = {"cutoff_low_max": cutoff_low_max, "cutoff_medium_max": cutoff_medium_max}
    inh_rating = rating_from_numeric_score(inh_score, **cutoffs)
    ctl_rating = rating_from_numeric_score(ctl_score, **cutoffs)
    cell, composite, cycle = RISK_EXPOSURE_MATRIX[(inh_rating, ctl_rating)]

    inh_trend = compute_trend(inh_score, prior_inherent_score)
    ctl_trend = compute_trend(ctl_score, prior_control_score)

    escalated = cell in ("B", "F") and (inh_trend == "INCREASING" or ctl_trend == "INCREASING")
    mandatory_100 = (cell == "C") or escalated

    if cell == "C" or escalated:
        tier = "TIER_1"
    elif cell in ("B", "F"):
        tier = "TIER_2"
    elif cell in ("A", "E", "I"):
        tier = "TIER_3"
    elif cell in ("D", "H"):
        tier = "CYCLE_24M"
    else:
        tier = "CYCLE_36M"

    return ExposureResult(
        inherent_score=inh_score,
        control_score=ctl_score,
        inherent_rating=inh_rating,
        control_rating=ctl_rating,
        matrix_cell=cell,
        composite_rating=composite,
        cycle_months=cycle,
        inherent_trend=inh_trend,
        control_trend=ctl_trend,
        escalated_to_cell_c=escalated,
        mandatory_100_pct_testing=mandatory_100,
        plan_tier=tier,
    )


def escalation_label(matrix_cell: str, composite_rating: str, escalated_to_cell_c: bool) -> str:
    """Exact Col W text from RBI_RBIA_Audit_Universe_Scoring_Engine-v4.xlsx."""
    if matrix_cell == "C" or composite_rating == "EH":
        return "Cell C - Immediate Audit & Top Mgmt Monitoring"
    if escalated_to_cell_c:
        return "ESCALATED: Treat as Cell C Urgency (100% Testing)"
    return "Standard Matrix Treatment"


def sampling_manday_rule(composite_rating: str, escalated_to_cell_c: bool) -> str:
    """Exact Col Z text from RBI_RBIA_Audit_Universe_Scoring_Engine-v4.xlsx."""
    if composite_rating == "EH" or (composite_rating == "VH" and escalated_to_cell_c):
        return "100% Testing | 1.50x Base Man-Days"
    if composite_rating == "VH":
        return "25% Sample (Min 30, Max 100) | 1.25x Base Man-Days"
    if composite_rating == "H":
        return "15% Sample (Min 25, Max 60) | 1.00x Base Man-Days"
    if composite_rating == "M":
        return "10% Sample (Min 15, Max 40) | 0.85x Base Man-Days"
    return "5% Sample + Surprise Check | 0.70x Base Man-Days"


def cycle_months_for_composite(composite_rating: str) -> int:
    """Exact Col D cycle from RBI_RBIA_Audit_Universe_Scoring_Engine-v4.xlsx."""
    if composite_rating in ("EH", "VH", "H"):
        return 12
    if composite_rating == "M":
        return 24
    return 36


def next_scheduled_quarter_label(last_audited_quarter: str | None) -> str:
    """Exact Col Y roll-forward formula from RBI_RBIA_Audit_Universe_Scoring_Engine-v4.xlsx."""
    q = (last_audited_quarter or "").strip().upper()
    if q in ("Q1", "Q2", "Q3", "Q4"):
        return f"{q} (Roll-Forward)"
    return "Q1 (New Entity - Assign Slot)"
