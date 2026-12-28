"""Exact formula verification tests for RBI_RBIA_Audit_Universe_Scoring_Engine-v10-FINAL.xlsx."""
import copy
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.core.v10_engine import (  # noqa: E402
    DEFAULT_V10_ENTITIES,
    compute_v10_workbook,
)


class TestV10WorkbookParity(unittest.TestCase):
    def test_baseline_fy2728_counts_and_scores_match_excel(self):
        wb = compute_v10_workbook(copy.deepcopy(DEFAULT_V10_ENTITIES), active_fy="FY 2728")
        summary = wb["methodology"]["summary"]
        self.assertEqual(summary["total_entities"], 36)
        self.assertEqual(summary["fy_counts"]["FY 2627"], 26)
        self.assertEqual(summary["fy_counts"]["FY 2728"], 10)
        self.assertEqual(
            summary["rating_counts"],
            {"EH": 3, "VH": 7, "H": 9, "M": 8, "L": 9},
        )
        self.assertEqual(wb["annual_plan"]["total_due"], 25)
        self.assertEqual(summary["active_plan_due"], 25)

        by_id = {r["entity_id"]: r for r in wb["universe"]}
        uam = by_id["ENT-2627-000000012"]
        self.assertEqual(uam["inherent_score"], "2.75")
        self.assertEqual(uam["control_score"], "2.55")
        self.assertEqual(uam["matrix_cell"], "Cell C")
        self.assertEqual(uam["composite_rating"], "EH")
        self.assertEqual(uam["cycle_months"], 12)
        self.assertEqual(uam["escalation_label"], "Cell C - Immediate Audit & Top Mgmt Monitoring")
        self.assertEqual(uam["sampling_rule"], "100% Testing | 1.50x Base Man-Days")
        self.assertEqual(uam["aap_seq"], 10)

        cbs = by_id["ENT-2728-000000027"]
        self.assertEqual(cbs["inherent_score"], "2.90")
        self.assertEqual(cbs["control_score"], "2.55")
        self.assertEqual(cbs["inherent_trend"], "New / Baseline")
        self.assertEqual(cbs["control_trend"], "New / Baseline")
        self.assertEqual(cbs["active_fy_period"], "01-Apr-2027 to 30-Jun-2027")

    def test_completed_excludes_from_annual_plan(self):
        rows = copy.deepcopy(DEFAULT_V10_ENTITIES)
        rows[1]["execution_status"] = "Completed"  # DLP (12M)
        wb = compute_v10_workbook(rows, active_fy="FY 2728")
        self.assertEqual(wb["annual_plan"]["total_due"], 24)
        dlp_ledger = next(r for r in wb["ledger"]["rows"] if r["seq"] == 2)
        self.assertTrue(dlp_ledger["cells"]["FY 2728"].startswith("Completed ("))
        aap_ids = [r["entity_id"] for r in wb["annual_plan"]["rows"]]
        self.assertNotIn("ENT-2627-000000002", aap_ids)

    def test_deferred_carries_forward_and_forces_q1(self):
        rows = copy.deepcopy(DEFAULT_V10_ENTITIES)
        rows[2]["execution_status"] = "Deferred"  # Data Migration Controls (12M, Q2)
        wb = compute_v10_workbook(rows, active_fy="FY 2627")
        ledger_row = next(r for r in wb["ledger"]["rows"] if r["seq"] == 3)
        self.assertEqual(ledger_row["cells"]["FY 2728"], "CARRIED FORWARD: 01-Jul-2025 to 31-Mar-2027")

    def test_vh_increasing_trend_escalates_to_cell_c_urgency(self):
        rows = copy.deepcopy(DEFAULT_V10_ENTITIES)
        # DLP is VH (Cell B). Lower prior_inh so current 2.50 > prior -> Increasing.
        rows[1]["prior_inh"] = "2.20"
        wb = compute_v10_workbook(rows, active_fy="FY 2728")
        dlp = next(r for r in wb["universe"] if r["seq"] == 2)
        self.assertEqual(dlp["inherent_trend"], "Increasing")
        self.assertTrue(dlp["escalated"])
        self.assertEqual(dlp["escalation_label"], "ESCALATED: Treat as Cell C Urgency (100% Testing)")
        self.assertEqual(dlp["sampling_rule"], "100% Testing | 1.50x Base Man-Days")
        aap_dlp = next(r for r in wb["annual_plan"]["rows"] if r["entity_id"] == dlp["entity_id"])
        self.assertIn("[CELL C URGENCY]", aap_dlp["guidance"])


if __name__ == "__main__":
    unittest.main()
