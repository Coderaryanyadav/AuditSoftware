"""Executable parity verification suite covering AuditSoftwareManual/ requirements:
- Blueprint v2.1 31 ID prefixes (incl. PRM, LKP, CFD, EPS, PLI)
- RBI Scoring Engine v4 Table 1A/1B weights, cutoffs, Cell A-I, Escalation, Roll-Forward Qtr
- AuditSoftware.pdf p.244 CHK failure penalty cap (-25.00 max)
- Dual-matrix separation (A-I macro vs P1-S4 micro) & anti-override residual lock
- Strict H/M/L rating enforcement (zero Critical tier)
"""
from __future__ import annotations

import ast
import sys
import unittest
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.execution_engine import MF_MATRIX, place_on_mf_matrix
from app.core.rbia_engine import (
    AXIS_CUTOFFS,
    RISK_EXPOSURE_MATRIX,
    SFB_INDUSTRY_BENCHMARK_WEIGHTS,
    cycle_months_for_composite,
    escalation_label,
    evaluate_risk_exposure,
    next_scheduled_quarter_label,
    sampling_manday_rule,
)
from app.core.remediation_engine import (
    compute_100_point_audit_rating,
    validate_residual_risk_change,
    validate_severity_hml,
)


def _load_allowed_prefixes() -> tuple[str, ...]:
    src = (Path(__file__).resolve().parents[1] / "app" / "core" / "ids.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    for node in tree.body:
        if isinstance(node, ast.AnnAssign) and getattr(node.target, "id", None) == "ALLOWED_PREFIXES":
            return tuple(ast.literal_eval(node.value))
    raise AssertionError("ALLOWED_PREFIXES not found in ids.py")


ALLOWED_PREFIXES = _load_allowed_prefixes()


class TestManualFullParity(unittest.TestCase):
    def test_blueprint_all_31_id_prefixes_present(self) -> None:
        required = {
            "ENT", "MTH", "ERA", "PLN", "AUD", "CAU", "RSK", "CTR", "STD",
            "CSM", "ING", "IND", "CHK", "OBS", "ACT", "RCA", "USR", "DSH", "LOG",
            "KNF", "BLK", "KRA", "ESC", "AFI", "EXT", "RVN",
            "PRM", "LKP", "CFD", "EPS", "PLI",
        }
        self.assertTrue(required.issubset(set(ALLOWED_PREFIXES)))

    def test_scoring_engine_v4_worked_examples(self) -> None:
        # IT Change Management: Inh 2.65 (H), Ctl 1.70 (M) -> Cell B (VH), 12m
        res = evaluate_risk_exposure(
            [(3, Decimal("35")), (3, Decimal("25")), (3, Decimal("15")), (2, Decimal("15")), (1, Decimal("10"))],
            [(2, Decimal("35")), (1, Decimal("30")), (2, Decimal("20")), (2, Decimal("15"))],
            prior_inherent_score=Decimal("2.65"),
            prior_control_score=Decimal("1.70"),
        )
        self.assertEqual(res.inherent_score, Decimal("2.65"))
        self.assertEqual(res.control_score, Decimal("1.70"))
        self.assertEqual((res.matrix_cell, res.composite_rating, res.cycle_months), ("B", "VH", 12))
        self.assertEqual(escalation_label(res.matrix_cell, res.composite_rating, res.escalated_to_cell_c), "Standard Matrix Treatment")
        self.assertIn("25% Sample", sampling_manday_rule(res.composite_rating, res.escalated_to_cell_c))
        self.assertEqual(cycle_months_for_composite("L"), 36)

        # Server Management: 1.00 (L), 1.00 (L) -> Cell G (L), 36m
        srv = evaluate_risk_exposure(
            [(1, Decimal("35")), (1, Decimal("25")), (1, Decimal("15")), (1, Decimal("15")), (1, Decimal("10"))],
            [(1, Decimal("35")), (1, Decimal("30")), (1, Decimal("20")), (1, Decimal("15"))],
        )
        self.assertEqual((srv.inherent_score, srv.control_score, srv.matrix_cell, srv.cycle_months), (Decimal("1.00"), Decimal("1.00"), "G", 36))

    def test_table_1a_1b_weights_and_roll_forward_quarter(self) -> None:
        inh_sum = sum(w for ax, w in SFB_INDUSTRY_BENCHMARK_WEIGHTS.values() if ax == "INHERENT")
        ctl_sum = sum(w for ax, w in SFB_INDUSTRY_BENCHMARK_WEIGHTS.values() if ax == "CONTROL")
        self.assertEqual(inh_sum, Decimal("100.00"))
        self.assertEqual(ctl_sum, Decimal("100.00"))
        self.assertEqual(len(AXIS_CUTOFFS), 3)
        self.assertEqual(len(RISK_EXPOSURE_MATRIX), 9)
        self.assertEqual(next_scheduled_quarter_label("Q1"), "Q1 (Roll-Forward)")
        self.assertEqual(next_scheduled_quarter_label(None), "Q1 (New Entity - Assign Slot)")

    def test_chk_failure_penalty_capped_at_25_per_pdf_p244(self) -> None:
        # 100% CHK failure rate must deduct at most 25.00 points -> 75.00 (M), NOT 50.00
        res = compute_100_point_audit_rating(chk_failure_rate_pct=Decimal("100.00"))
        self.assertEqual(res["control_health_score"], Decimal("75.00"))
        self.assertEqual(res["report_rating"], "M")

    def test_dual_matrix_and_strict_hml_locks(self) -> None:
        self.assertEqual(len(MF_MATRIX), 9)
        p1 = place_on_mf_matrix(3, 3)
        self.assertEqual((p1.matrix_cell, p1.risk_score, p1.requires_manager_signoff), ("P1", 9, True))
        self.assertEqual(validate_severity_hml("H"), "H")
        with self.assertRaises(ValueError):
            validate_severity_hml("CRITICAL")
        with self.assertRaises(ValueError):
            validate_residual_risk_change(
                inherent_risk_score=9,
                new_residual_risk_score=4,
                has_failed_chk=True,
                has_open_obs=False,
            )


if __name__ == "__main__":
    unittest.main()
