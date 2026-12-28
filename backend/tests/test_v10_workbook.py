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
    default_methodology_config,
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

    def test_custom_weights_cutoffs_and_matrix_recompute_universe(self):
        cfg = default_methodology_config()
        # Shift P8 weight from 35% to 50% and P2 from 25% to 10% (sum still 100%)
        for row in cfg["table_1a"]:
            if row["param_number"] == 8:
                row["weight_num"] = 50
            elif row["param_number"] == 2:
                row["weight_num"] = 10
        # Raise Low cutoff to 1.90 and change Cell G cycle from 36M to 24M
        cfg["cutoff_low_max"] = "1.90"
        cfg["matrix_cells"]["Cell G"]["cycle_months"] = 24

        wb = compute_v10_workbook(copy.deepcopy(DEFAULT_V10_ENTITIES), active_fy="FY 2728", config=cfg)
        by_id = {r["entity_id"]: r for r in wb["universe"]}
        # Data Migration Controls (seq=3): P8=3, P2=3, P6=2, P3=1, P9=2
        # Default = 3*0.35 + 3*0.25 + 2*0.15 + 1*0.15 + 2*0.10 = 2.45
        # With P8=50%, P2=10%: 3*0.50 + 3*0.10 + 2*0.15 + 1*0.15 + 2*0.10 = 2.45
        # Inventory Mgmt (seq=1): P8=1, P2=1, P6=2, P3=1, P9=2 => Cell G now 24M
        inv = by_id["ENT-2627-000000001"]
        self.assertEqual(inv["matrix_cell"], "Cell G")
        self.assertEqual(inv["cycle_months"], 24)
        # Capacity Mgmt (seq=6): inh=2.00, ctl=1.35 -> with cutoff_low_max=1.90 still M/L
        # DLP (seq=2): P8=3, P2=2, P6=3, P3=2, P9=2 => 1.50 + 0.20 + 0.45 + 0.30 + 0.20 = 2.65 (was 2.50!)
        dlp = by_id["ENT-2627-000000002"]
        self.assertEqual(dlp["inherent_score"], "2.65")
        self.assertEqual(wb["methodology"]["cutoff_low_max"], "1.90")
        p8_meta = next(r for r in wb["methodology"]["table_1a"] if r["param_number"] == 8)
        self.assertEqual(p8_meta["weight_pct"], "50%")


if __name__ == "__main__":
    unittest.main()
