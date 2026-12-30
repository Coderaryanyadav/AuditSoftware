"""Targeted regression tests for financial & business-logic fixes (FIN-01..FIN-12)."""
from __future__ import annotations

import ast
import sys
import unittest
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))

from app.core.discrepancy import _normalize_inr_decimal  # noqa: E402
from app.core.rbia_engine import (  # noqa: E402
    evaluate_risk_exposure,
    q2,
    rating_from_numeric_score,
    validate_methodology_weights,
)
from app.core.remediation_engine import (  # noqa: E402
    compute_100_point_audit_rating,
    validate_observation_closure,
    validate_residual_risk_change,
)
from app.core.time_utils import ist_date  # noqa: E402
from app.core.v10_engine import (  # noqa: E402
    compute_base_ledger_period,
    compute_ledger_row,
    compute_v10_workbook,
    default_methodology_config,
)
from app.core.v13_engine import (  # noqa: E402
    _pct_1dp,
    quarterly_workload_breakdown,
    risk_distribution_summary,
)


class TestFinancialLogicRegressions(unittest.TestCase):
    # FIN-01: 100-point rating caps, None/NaN/negative policy guards, H-tier score alignment
    def test_rating_none_overrides_and_bad_values(self) -> None:
        res = compute_100_point_audit_rating(
            high_obs_count=1,
            deductions={"high": None, "cap": None},
        )
        self.assertEqual(res["control_health_score"], Decimal("69.99"))
        self.assertEqual(res["report_rating"], "M")

        for bad in (Decimal("-1.00"), Decimal("NaN"), Decimal("Infinity"), "abc"):
            with self.assertRaises(ValueError):
                compute_100_point_audit_rating(chk_failure_rate_pct=bad)  # type: ignore[arg-type]
        with self.assertRaises(ValueError):
            compute_100_point_audit_rating(deductions={"high": Decimal("-5.00")})
        with self.assertRaises(ValueError):
            compute_100_point_audit_rating(deductions={"cap": Decimal("105.00")})
        with self.assertRaises(ValueError):
            compute_100_point_audit_rating(high_obs_count=1, repeat_obs_count=2)

    def test_two_high_obs_score_and_rating_consistent(self) -> None:
        res = compute_100_point_audit_rating(high_obs_count=2)
        self.assertLessEqual(res["control_health_score"], Decimal("59.99"))
        self.assertEqual(res["report_rating"], "H")

    # FIN-02: ACT_STATUSES matches DB ck_act_status constraint exactly (AST check, zero DB dep)
    def test_act_status_enum_matches_db_constraint(self) -> None:
        rem_src = (ROOT / "backend/app/api/v1/remediation.py").read_text(encoding="utf-8")
        mod_src = (ROOT / "backend/app/models/rbia.py").read_text(encoding="utf-8")
        self.assertIn(
            'ACT_STATUSES = frozenset({"OPEN", "SUBMITTED_FOR_VERIFICATION", "VERIFIED_CLOSED", "REOPENED"})',
            rem_src,
        )
        self.assertIn(
            "status IN ('OPEN','SUBMITTED_FOR_VERIFICATION','VERIFIED_CLOSED','REOPENED')",
            mod_src,
        )
        self.assertIn("new_status not in ACT_STATUSES", rem_src)

    # FIN-03: WORM hash-chain advisory lock and full preimage coverage
    def test_audit_logger_lock_and_preimage(self) -> None:
        src = (ROOT / "backend/app/core/audit_logger.py").read_text(encoding="utf-8")
        self.assertIn("pg_advisory_xact_lock(724090)", src)
        tree = ast.parse(src)
        fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "compute_log_row_hash")
        arg_names = {a.arg for a in fn.args.kwonlyargs}
        for required in ("old_value_json", "actor_role", "module_name", "audit_id_context", "ip_address"):
            self.assertIn(required, arg_names)

    # FIN-04: v13_engine returns pure-Decimal ROUND_HALF_UP strings (zero float)
    def test_v13_percentages_are_pure_decimal_strings(self) -> None:
        self.assertEqual(_pct_1dp(1, 3), "33.3")
        self.assertEqual(_pct_1dp(0, 0), "0.0")
        self.assertIsInstance(_pct_1dp(1, 2), str)
        q_rows = quarterly_workload_breakdown([
            {"scheduled_quarter": "Q1", "composite_rating": "EH"},
            {"scheduled_quarter": "Q2", "composite_rating": "H"},
        ])
        self.assertEqual(q_rows[0]["pct_of_plan"], "50.0")
        r_rows = risk_distribution_summary(
            [{"composite_rating": "EH", "is_sunset": False}],
            [{"composite_rating": "EH"}],
        )
        self.assertEqual(r_rows[0]["pct_universe"], "100.0")

    # FIN-05: rbia_engine boundaries, SPLIT weight preservation, invalid cutoffs/NaN/partial weights
    def test_rbia_engine_invariants(self) -> None:
        for bad in ("NaN", "Infinity", "not-a-num"):
            with self.assertRaises(ValueError):
                q2(bad)
        self.assertEqual(rating_from_numeric_score(Decimal("1.66")), "L")
        self.assertEqual(rating_from_numeric_score(Decimal("1.67")), "M")
        self.assertEqual(rating_from_numeric_score(Decimal("2.33")), "M")
        self.assertEqual(rating_from_numeric_score(Decimal("2.34")), "H")
        with self.assertRaises(ValueError):
            rating_from_numeric_score(Decimal("2.00"), cutoff_low_max=Decimal("2.50"), cutoff_medium_max=Decimal("1.50"))
        with self.assertRaises(ValueError):
            evaluate_risk_exposure([(3, Decimal("50.00"))], [(1, Decimal("100.00"))])
        # Odd SPLIT weight sums cleanly to exact total with zero rounding drift
        res = validate_methodology_weights([("SPLIT", Decimal("33.33")), ("INHERENT", Decimal("83.33")), ("CONTROL", Decimal("83.34"))])
        self.assertTrue(res["is_valid"])
        self.assertEqual(res["inherent_sum"], Decimal("100.00"))
        self.assertEqual(res["control_sum"], Decimal("100.00"))

    # FIN-06: v10_engine sub-annual cycles, stale last_carried_end reset, invalid config guards
    def test_v10_engine_cycles_carry_forward_and_guards(self) -> None:
        self.assertEqual(
            compute_base_ledger_period(2026, 6, "Q1", 2026, is_baseline=True),
            "01-Apr-2026 to 31-Mar-2027",
        )
        # Deferred in FY 2728 for 24M cycle must NOT leak stale carry end into FY 2930
        cells = compute_ledger_row(
            2026,
            24,
            "Q1",
            status_by_fy={"FY 2728": "Deferred"},
            is_baseline=True,
        )
        self.assertEqual(cells["FY 2829"], "CARRIED FORWARD: 01-Apr-2025 to 31-Mar-2028")
        self.assertEqual(cells["FY 2930"], "01-Apr-2028 to 31-Mar-2029")
        self.assertEqual(cells["FY 3132"], "01-Apr-2029 to 31-Mar-2031")

        cfg = default_methodology_config()
        cfg["matrix_cells"]["Cell C"]["cycle_months"] = 0
        with self.assertRaises(ValueError):
            compute_v10_workbook([], config=cfg)

    # FIN-07: discrepancy INR normalization uses ROUND_HALF_UP and rejects negative/NaN
    def test_discrepancy_round_half_up_and_guards(self) -> None:
        self.assertEqual(_normalize_inr_decimal("1.005"), Decimal("1.01"))
        self.assertEqual(_normalize_inr_decimal("2.5 lakh"), Decimal("250000.00"))
        self.assertIsNone(_normalize_inr_decimal("-100"))
        self.assertIsNone(_normalize_inr_decimal("NaN"))

    # FIN-09: IST business date crosses April 1 FY boundary before UTC
    def test_ist_date_fy_boundary(self) -> None:
        utc_dt = datetime(2026, 3, 31, 20, 0, 0, tzinfo=UTC)  # 2026-04-01 01:30 IST
        self.assertEqual(ist_date(utc_dt), date(2026, 4, 1))

    # FIN-11: residual risk range & anti-override lock + observation closure lock
    def test_residual_and_closure_locks(self) -> None:
        with self.assertRaises(ValueError):
            validate_residual_risk_change(inherent_risk_score=0, new_residual_risk_score=1, has_failed_chk=False, has_open_obs=False)
        with self.assertRaises(ValueError):
            validate_residual_risk_change(inherent_risk_score=6, new_residual_risk_score=4, has_failed_chk=True, has_open_obs=False)
        with self.assertRaises(ValueError):
            validate_observation_closure([])
        with self.assertRaises(ValueError):
            validate_observation_closure([{"status": "VERIFIED_CLOSED", "closure_workpaper_url": ""}])

    # FIN-12: v10_service source invariant (FINALIZED wins before override)
    def test_audits_first_finalized_precedence(self) -> None:
        src = (ROOT / "backend/app/services/v10_service.py").read_text(encoding="utf-8")
        idx_fin = src.index('audit_for_fy.status == "FINALIZED"')
        idx_ov = src.index('if override_status in ("Deferred", "Planned"):')
        self.assertLess(idx_fin, idx_ov)

    # Excel Audit_Universe_Master F6/G6 parity: Future before Sunset + boundary dates
    def test_v10_lifecycle_future_before_sunset_and_boundaries(self) -> None:
        from app.core.v10_engine import compute_v10_workbook

        base = {
            "p8": 2, "p2": 2, "p6": 2, "p3": 2, "p9": 2,
            "p1": 2, "p4": 2, "p5": 2, "p7": 2,
            "target_qtr": "Q1", "execution_status": "Planned",
            "prior_inh": None, "prior_ctl": None,
        }
        wb = compute_v10_workbook(
            [
                # Future FY + disable_date before PlanStart -> Excel F6 says Future (Post Plan FY)
                {**base, "seq": 1, "entity_id": "ENT-2829-000000001", "entity_name": "Future+Sunset", "discovery_fy": "FY 2829", "disable_date": "2026-01-01"},
                # Sunset == PlanStart (01-Apr-2026) -> Active & eligible=True (C6 >= PlanStart)
                {**base, "seq": 2, "entity_id": "ENT-2627-000000002", "entity_name": "On Boundary", "discovery_fy": "FY 2627", "disable_date": "2026-04-01"},
                # Sunset == PlanStart - 1 day (31-Mar-2026) -> Sunset / Excluded & eligible=False
                {**base, "seq": 3, "entity_id": "ENT-2627-000000003", "entity_name": "Before Boundary", "discovery_fy": "FY 2627", "disable_date": "2026-03-31"},
            ],
            active_fy="FY 2627",
        )
        by_id = {u["entity_id"]: u for u in wb["universe"]}
        self.assertEqual(by_id["ENT-2829-000000001"]["lifecycle_status"], "Future (Post Plan FY)")
        self.assertFalse(by_id["ENT-2829-000000001"]["eligible_for_plan"])
        self.assertEqual(by_id["ENT-2627-000000002"]["lifecycle_status"], "Active")
        self.assertTrue(by_id["ENT-2627-000000002"]["eligible_for_plan"])
        self.assertEqual(by_id["ENT-2627-000000003"]["lifecycle_status"], "Sunset / Excluded")
        self.assertFalse(by_id["ENT-2627-000000003"]["eligible_for_plan"])

    def test_v10_workbook_guards_sunset_before_discovery_and_persists_csv_entry_date(self) -> None:
        src = (ROOT / "backend/app/api/v1/v10_workbook.py").read_text(encoding="utf-8")
        self.assertIn("if effective_entry_dt is not None and entity.disable_date < effective_entry_dt:", src)
        self.assertIn('custom_data_row["v10_entry_date"] = entry_dt.isoformat()', src)
        self.assertIn("if disable_dt is not None and entry_dt is not None and disable_dt < entry_dt:", src)


if __name__ == "__main__":
    unittest.main()
