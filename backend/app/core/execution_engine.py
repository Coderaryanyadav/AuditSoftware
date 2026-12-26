"""Per-Audit Risk Prioritisation Matrix (Magnitude M x Frequency F = 1-9, P1-S4)."""
from __future__ import annotations

from dataclasses import dataclass

# Exact RBI Matrix cells + Score=3 tie-breaker: (3,1) -> P4 Pink, (1,3) -> S2 White
MF_MATRIX: dict[tuple[int, int], tuple[str, str, str, str, int]] = {
    # (M, F): (cell, zone, label, rating_hml, queue_order)
    (3, 3): ("P1", "PINK", "100% Testing / Day-1 Indent", "H", 1),
    (3, 2): ("P2", "PINK", "50-75% High Sample", "H", 2),
    (2, 3): ("P3", "PINK", "Full-Population CAATs / Log Analytics", "H", 3),
    (3, 1): ("P4", "PINK", "100% Targeted Event / Tail-Risk Testing", "M", 4),
    (2, 2): ("P5", "PINK", "25-40% Standard Sample", "M", 5),
    (2, 1): ("S1", "WHITE", "10-15% Reduced Sample", "L", 6),
    (1, 3): ("S2", "WHITE", "Quick Hygiene Spot-Check", "L", 7),
    (1, 2): ("S3", "WHITE", "5-Item Walkthrough", "L", 8),
    (1, 1): ("S4", "WHITE", "Rotational / Design Check (Never Excluded)", "L", 9),
}


@dataclass(frozen=True)
class MatrixPlacement:
    magnitude: int
    frequency: int
    risk_score: int
    matrix_cell: str
    zone: str
    recommended_approach: str
    severity_hml: str
    queue_order: int
    requires_manager_signoff: bool


def compute_inherent_magnitude(p1_fin: int, p2_reg: int, p3_ops: int, p4_rep: int, p5_cust: int) -> int:
    values = [p1_fin, p2_reg, p3_ops, p4_rep, p5_cust]
    if any(v not in (1, 2, 3) for v in values):
        raise ValueError("All 5 magnitude parameters must be strictly 1, 2, or 3.")
    return max(values)


def place_on_mf_matrix(magnitude: int, frequency: int) -> MatrixPlacement:
    if magnitude not in (1, 2, 3) or frequency not in (1, 2, 3):
        raise ValueError("Magnitude and Frequency must be strictly 1, 2, or 3.")
    cell, zone, approach, rating, order = MF_MATRIX[(magnitude, frequency)]
    return MatrixPlacement(
        magnitude=magnitude,
        frequency=frequency,
        risk_score=magnitude * frequency,
        matrix_cell=cell,
        zone=zone,
        recommended_approach=approach,
        severity_hml=rating,
        queue_order=order,
        requires_manager_signoff=(zone == "PINK"),
    )


def check_p1_p5_manager_signoff(scope_risks: list[dict]) -> list[str]:
    """Return display IDs of Pink-Zone (P1-P5) risks missing Audit_Manager sign-off."""
    unsigned: list[str] = []
    for r in scope_risks:
        cell = str(r.get("inherent_matrix_cell", ""))
        if cell in ("P1", "P2", "P3", "P4", "P5") and not r.get("manager_signed_off"):
            unsigned.append(str(r.get("risk_display_id") or r.get("id") or "UNKNOWN"))
    return unsigned
