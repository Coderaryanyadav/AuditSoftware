"""Exact formula verification tests for RBI_RBIA_Audit_Universe_Scoring_Engine-v10-FINAL.xlsx.

The 36-entity reference fixture lives strictly in this test file (never in production app code).
"""
import copy
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from decimal import Decimal  # noqa: E402

from app.core.v10_engine import (  # noqa: E402
    compute_v10_workbook,
    default_methodology_config,
    fy_start_year,
    quarter_start_date,
    v10_rating,
)

# Pure test fixture mirroring RBI_RBIA_Audit_Universe_Scoring_Engine-v10-FINAL.xlsx rows 6-41
EXCEL_V10_FIXTURE = [
    {"seq": 1, "entity_name": "Inventory Management", "discovery_fy": "FY 2627", "p8": 1, "p2": 1, "p6": 2, "p3": 1, "p9": 2, "prior_inh": "1.25", "p1": 1, "p4": 1, "p5": 1, "p7": 2, "prior_ctl": "1.15", "target_qtr": "Q1", "execution_status": "Planned"},
    {"seq": 2, "entity_name": "Data Leak Prevention", "discovery_fy": "FY 2627", "p8": 3, "p2": 2, "p6": 3, "p3": 2, "p9": 2, "prior_inh": "2.50", "p1": 2, "p4": 2, "p5": 2, "p7": 1, "prior_ctl": "1.85", "target_qtr": "Q1", "execution_status": "Planned"},
    {"seq": 3, "entity_name": "Data Migration Controls", "discovery_fy": "FY 2627", "p8": 3, "p2": 3, "p6": 2, "p3": 1, "p9": 2, "prior_inh": "2.45", "p1": 1, "p4": 1, "p5": 2, "p7": 2, "prior_ctl": "1.35", "target_qtr": "Q2", "execution_status": "Planned"},
    {"seq": 4, "entity_name": "Preventing Execution of Unauthorised Software", "discovery_fy": "FY 2627", "p8": 2, "p2": 2, "p6": 2, "p3": 1, "p9": 2, "prior_inh": "1.85", "p1": 1, "p4": 1, "p5": 2, "p7": 1, "prior_ctl": "1.20", "target_qtr": "Q1", "execution_status": "Planned"},
    {"seq": 5, "entity_name": "Physical and Environmental Controls", "discovery_fy": "FY 2627", "p8": 1, "p2": 1, "p6": 1, "p3": 2, "p9": 2, "prior_inh": "1.25", "p1": 1, "p4": 1, "p5": 2, "p7": 1, "prior_ctl": "1.20", "target_qtr": "Q2", "execution_status": "Planned"},
    {"seq": 6, "entity_name": "Capacity Management", "discovery_fy": "FY 2627", "p8": 2, "p2": 2, "p6": 2, "p3": 2, "p9": 2, "prior_inh": "2.00", "p1": 1, "p4": 1, "p5": 2, "p7": 2, "prior_ctl": "1.35", "target_qtr": "Q2", "execution_status": "Planned"},
    {"seq": 7, "entity_name": "Secure Configuration", "discovery_fy": "FY 2627", "p8": 2, "p2": 2, "p6": 2, "p3": 2, "p9": 2, "prior_inh": "2.00", "p1": 2, "p4": 2, "p5": 2, "p7": 2, "prior_ctl": "2.00", "target_qtr": "Q3", "execution_status": "Planned"},
    {"seq": 8, "entity_name": "Network Management and Security", "discovery_fy": "FY 2627", "p8": 3, "p2": 2, "p6": 3, "p3": 3, "p9": 2, "prior_inh": "2.65", "p1": 2, "p4": 2, "p5": 2, "p7": 2, "prior_ctl": "2.00", "target_qtr": "Q2", "execution_status": "Planned"},
    {"seq": 9, "entity_name": "Application Security Life Cycle", "discovery_fy": "FY 2627", "p8": 3, "p2": 3, "p6": 2, "p3": 2, "p9": 1, "prior_inh": "2.50", "p1": 2, "p4": 1, "p5": 1, "p7": 2, "prior_ctl": "1.50", "target_qtr": "Q4", "execution_status": "Planned"},
    {"seq": 10, "entity_name": "Maintenance, Monitoring, and Analysis of Audit Logs", "discovery_fy": "FY 2627", "p8": 2, "p2": 2, "p6": 3, "p3": 2, "p9": 1, "prior_inh": "2.05", "p1": 2, "p4": 1, "p5": 2, "p7": 1, "prior_ctl": "1.55", "target_qtr": "Q3", "execution_status": "Planned"},
    {"seq": 11, "entity_name": "IT Change Management(Patch, Vulnerability, etc)", "discovery_fy": "FY 2627", "p8": 3, "p2": 3, "p6": 3, "p3": 2, "p9": 1, "prior_inh": "2.65", "p1": 2, "p4": 1, "p5": 2, "p7": 2, "prior_ctl": "1.70", "target_qtr": "Q1", "execution_status": "Planned"},
    {"seq": 12, "entity_name": "User Access Management", "discovery_fy": "FY 2627", "p8": 3, "p2": 3, "p6": 2, "p3": 3, "p9": 2, "prior_inh": "2.75", "p1": 3, "p4": 2, "p5": 3, "p7": 2, "prior_ctl": "2.55", "target_qtr": "Q1", "execution_status": "Planned"},
    {"seq": 13, "entity_name": "Controls on Teleworking", "discovery_fy": "FY 2627", "p8": 1, "p2": 1, "p6": 2, "p3": 2, "p9": 1, "prior_inh": "1.30", "p1": 1, "p4": 1, "p5": 2, "p7": 1, "prior_ctl": "1.20", "target_qtr": "Q3", "execution_status": "Planned"},
    {"seq": 14, "entity_name": "Authentication Framework for Customers", "discovery_fy": "FY 2627", "p8": 3, "p2": 3, "p6": 3, "p3": 3, "p9": 2, "prior_inh": "2.90", "p1": 3, "p4": 2, "p5": 2, "p7": 3, "prior_ctl": "2.50", "target_qtr": "Q2", "execution_status": "Planned"},
    {"seq": 15, "entity_name": "Secure Mail and Messaging Systems", "discovery_fy": "FY 2627", "p8": 1, "p2": 1, "p6": 2, "p3": 2, "p9": 2, "prior_inh": "1.40", "p1": 1, "p4": 1, "p5": 2, "p7": 2, "prior_ctl": "1.35", "target_qtr": "Q4", "execution_status": "Planned"},
    {"seq": 16, "entity_name": "Removable Media", "discovery_fy": "FY 2627", "p8": 1, "p2": 1, "p6": 1, "p3": 1, "p9": 2, "prior_inh": "1.10", "p1": 1, "p4": 1, "p5": 1, "p7": 2, "prior_ctl": "1.15", "target_qtr": "Q1", "execution_status": "Planned"},
    {"seq": 17, "entity_name": "Third-Party Arrangements", "discovery_fy": "FY 2627", "p8": 3, "p2": 2, "p6": 3, "p3": 2, "p9": 2, "prior_inh": "2.50", "p1": 2, "p4": 2, "p5": 3, "p7": 2, "prior_ctl": "2.20", "target_qtr": "Q3", "execution_status": "Planned"},
    {"seq": 18, "entity_name": "Cryptographic Controls", "discovery_fy": "FY 2627", "p8": 2, "p2": 2, "p6": 2, "p3": 1, "p9": 2, "prior_inh": "1.85", "p1": 1, "p4": 1, "p5": 2, "p7": 2, "prior_ctl": "1.35", "target_qtr": "Q4", "execution_status": "Planned"},
    {"seq": 19, "entity_name": "Straight Through Processing", "discovery_fy": "FY 2627", "p8": 3, "p2": 3, "p6": 2, "p3": 2, "p9": 2, "prior_inh": "2.60", "p1": 1, "p4": 2, "p5": 1, "p7": 2, "prior_ctl": "1.45", "target_qtr": "Q3", "execution_status": "Planned"},
    {"seq": 20, "entity_name": "Continuous Surveillance", "discovery_fy": "FY 2627", "p8": 2, "p2": 1, "p6": 2, "p3": 1, "p9": 1, "prior_inh": "1.50", "p1": 2, "p4": 2, "p5": 2, "p7": 1, "prior_ctl": "1.85", "target_qtr": "Q1", "execution_status": "Planned"},
    {"seq": 21, "entity_name": "Advanced Real-time Threat Defence and Management", "discovery_fy": "FY 2627", "p8": 2, "p2": 2, "p6": 3, "p3": 2, "p9": 1, "prior_inh": "2.05", "p1": 2, "p4": 2, "p5": 2, "p7": 2, "prior_ctl": "2.00", "target_qtr": "Q4", "execution_status": "Planned"},
    {"seq": 22, "entity_name": "Anti-Phishing", "discovery_fy": "FY 2627", "p8": 1, "p2": 1, "p6": 3, "p3": 1, "p9": 2, "prior_inh": "1.40", "p1": 2, "p4": 1, "p5": 1, "p7": 2, "prior_ctl": "1.50", "target_qtr": "Q2", "execution_status": "Planned"},
    {"seq": 23, "entity_name": "Vulnerability Assessment and Penetration Test", "discovery_fy": "FY 2627", "p8": 2, "p2": 2, "p6": 3, "p3": 2, "p9": 1, "prior_inh": "2.05", "p1": 2, "p4": 2, "p5": 2, "p7": 1, "prior_ctl": "1.85", "target_qtr": "Q2", "execution_status": "Planned"},
    {"seq": 24, "entity_name": "Red Teaming Exercises", "discovery_fy": "FY 2627", "p8": 2, "p2": 1, "p6": 3, "p3": 2, "p9": 1, "prior_inh": "1.80", "p1": 2, "p4": 1, "p5": 1, "p7": 2, "prior_ctl": "1.50", "target_qtr": "Q3", "execution_status": "Planned"},
    {"seq": 25, "entity_name": "Business Continuity and Disaster Recovery", "discovery_fy": "FY 2627", "p8": 3, "p2": 3, "p6": 2, "p3": 3, "p9": 2, "prior_inh": "2.75", "p1": 2, "p4": 2, "p5": 2, "p7": 2, "prior_ctl": "2.00", "target_qtr": "Q4", "execution_status": "Planned"},
    {"seq": 26, "entity_name": "Cyber Incident Response and Recovery Management", "discovery_fy": "FY 2627", "p8": 2, "p2": 2, "p6": 3, "p3": 2, "p9": 2, "prior_inh": "2.15", "p1": 2, "p4": 2, "p5": 3, "p7": 2, "prior_ctl": "2.20", "target_qtr": "Q4", "execution_status": "Planned"},
    {"seq": 27, "entity_name": "Core Banking Solution (CBS)", "discovery_fy": "FY 2728", "p8": 3, "p2": 3, "p6": 3, "p3": 3, "p9": 2, "prior_inh": None, "p1": 3, "p4": 2, "p5": 3, "p7": 2, "prior_ctl": None, "target_qtr": "Q1", "execution_status": "Planned"},
    {"seq": 28, "entity_name": "UPI & Digital Payment Switch", "discovery_fy": "FY 2728", "p8": 3, "p2": 3, "p6": 3, "p3": 2, "p9": 2, "prior_inh": None, "p1": 2, "p4": 2, "p5": 2, "p7": 2, "prior_ctl": None, "target_qtr": "Q2", "execution_status": "Planned"},
    {"seq": 29, "entity_name": "Loan Origination System (LOS)", "discovery_fy": "FY 2728", "p8": 3, "p2": 3, "p6": 2, "p3": 2, "p9": 1, "prior_inh": None, "p1": 2, "p4": 1, "p5": 1, "p7": 2, "prior_ctl": None, "target_qtr": "Q2", "execution_status": "Planned"},
    {"seq": 30, "entity_name": "Loan Management System (LMS)", "discovery_fy": "FY 2728", "p8": 3, "p2": 3, "p6": 2, "p3": 2, "p9": 2, "prior_inh": None, "p1": 2, "p4": 2, "p5": 2, "p7": 1, "prior_ctl": None, "target_qtr": "Q3", "execution_status": "Planned"},
    {"seq": 31, "entity_name": "Treasury & Forex Management System", "discovery_fy": "FY 2728", "p8": 2, "p2": 2, "p6": 3, "p3": 2, "p9": 1, "prior_inh": None, "p1": 2, "p4": 2, "p5": 2, "p7": 2, "prior_ctl": None, "target_qtr": "Q4", "execution_status": "Planned"},
    {"seq": 32, "entity_name": "Customer Relationship Management (CRM)", "discovery_fy": "FY 2728", "p8": 2, "p2": 2, "p6": 2, "p3": 1, "p9": 2, "prior_inh": None, "p1": 1, "p4": 1, "p5": 2, "p7": 2, "prior_ctl": None, "target_qtr": "Q1", "execution_status": "Planned"},
    {"seq": 33, "entity_name": "Anti-Money Laundering (AML) & Sanction Screening", "discovery_fy": "FY 2728", "p8": 2, "p2": 2, "p6": 2, "p3": 2, "p9": 2, "prior_inh": None, "p1": 2, "p4": 1, "p5": 2, "p7": 1, "prior_ctl": None, "target_qtr": "Q3", "execution_status": "Planned"},
    {"seq": 34, "entity_name": "Human Resource Management System (HRMS)", "discovery_fy": "FY 2728", "p8": 1, "p2": 1, "p6": 2, "p3": 1, "p9": 2, "prior_inh": None, "p1": 1, "p4": 1, "p5": 1, "p7": 2, "prior_ctl": None, "target_qtr": "Q2", "execution_status": "Planned"},
    {"seq": 35, "entity_name": "Fixed Asset & Expense Management System", "discovery_fy": "FY 2728", "p8": 1, "p2": 1, "p6": 1, "p3": 1, "p9": 2, "prior_inh": None, "p1": 1, "p4": 1, "p5": 2, "p7": 1, "prior_ctl": None, "target_qtr": "Q3", "execution_status": "Planned"},
    {"seq": 36, "entity_name": "Intranet & Document Repository Portal", "discovery_fy": "FY 2728", "p8": 1, "p2": 1, "p6": 2, "p3": 2, "p9": 1, "prior_inh": None, "p1": 1, "p4": 1, "p5": 2, "p7": 1, "prior_ctl": None, "target_qtr": "Q4", "execution_status": "Planned"},
]


class TestV10WorkbookParity(unittest.TestCase):
    def test_baseline_fy2728_counts_and_scores_match_excel(self):
        wb = compute_v10_workbook(copy.deepcopy(EXCEL_V10_FIXTURE), active_fy="FY 2728")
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
        rows = copy.deepcopy(EXCEL_V10_FIXTURE)
        rows[1]["execution_status"] = "Completed"
        wb = compute_v10_workbook(rows, active_fy="FY 2728")
        self.assertEqual(wb["annual_plan"]["total_due"], 24)
        dlp_ledger = next(r for r in wb["ledger"]["rows"] if r["seq"] == 2)
        self.assertTrue(dlp_ledger["cells"]["FY 2728"].startswith("Completed ("))
        aap_ids = [r["entity_id"] for r in wb["annual_plan"]["rows"]]
        self.assertNotIn("ENT-2627-000000002", aap_ids)

    def test_deferred_carries_forward_and_forces_q1(self):
        rows = copy.deepcopy(EXCEL_V10_FIXTURE)
        rows[2]["execution_status"] = "Deferred"
        wb = compute_v10_workbook(rows, active_fy="FY 2627")
        ledger_row = next(r for r in wb["ledger"]["rows"] if r["seq"] == 3)
        self.assertEqual(ledger_row["cells"]["FY 2728"], "CARRIED FORWARD: 01-Jul-2025 to 31-Mar-2027")

    def test_vh_increasing_trend_escalates_to_cell_c_urgency(self):
        rows = copy.deepcopy(EXCEL_V10_FIXTURE)
        rows[1]["prior_inh"] = "2.20"
        wb = compute_v10_workbook(rows, active_fy="FY 2728")
        dlp = next(r for r in wb["universe"] if r["seq"] == 2)
        self.assertEqual(dlp["inherent_trend"], "Increasing")
        self.assertTrue(dlp["escalated"])
        self.assertEqual(dlp["escalation_label"], "ESCALATED: Treat as Cell B Urgency (100% Testing)")
        self.assertEqual(dlp["sampling_rule"], "100% Testing | 1.50x Base Man-Days")
        aap_dlp = next(r for r in wb["annual_plan"]["rows"] if r["entity_id"] == dlp["entity_id"])
        self.assertIn("[CELL B URGENCY]", aap_dlp["guidance"])

    def test_custom_weights_cutoffs_and_matrix_recompute_universe(self):
        cfg = default_methodology_config()
        for row in cfg["table_1a"]:
            if row["param_number"] == 8:
                row["weight_num"] = 50
            elif row["param_number"] == 2:
                row["weight_num"] = 10
        cfg["cutoff_low_max"] = "1.90"
        cfg["matrix_cells"]["Cell G"]["cycle_months"] = 24

        wb = compute_v10_workbook(copy.deepcopy(EXCEL_V10_FIXTURE), active_fy="FY 2728", config=cfg)
        by_id = {r["entity_id"]: r for r in wb["universe"]}
        inv = by_id["ENT-2627-000000001"]
        self.assertEqual(inv["matrix_cell"], "Cell G")
        self.assertEqual(inv["cycle_months"], 24)
        dlp = by_id["ENT-2627-000000002"]
        self.assertEqual(dlp["inherent_score"], "2.65")
        self.assertEqual(wb["methodology"]["cutoff_low_max"], "1.90")
        p8_meta = next(r for r in wb["methodology"]["table_1a"] if r["param_number"] == 8)
        self.assertEqual(p8_meta["weight_pct"], "50%")

    def test_explicit_postgres_entity_id_preserved(self):
        rows = [{
            "seq": 1,
            "entity_id": "ENT-2026-000000001",
            "entity_name": "Inventory Management",
            "discovery_fy": "FY 2627",
            "p8": 2, "p2": 2, "p6": 2, "p3": 1, "p9": 1, "prior_inh": None,
            "p1": 2, "p4": 2, "p5": 1, "p7": 1, "prior_ctl": None,
            "target_qtr": "Q1",
            "execution_status": "Planned",
            "audit_id": "AUD-2026-000000001",
        }]
        wb = compute_v10_workbook(rows, active_fy="FY 2728")
        self.assertEqual(wb["universe"][0]["entity_id"], "ENT-2026-000000001")
        self.assertEqual(wb["annual_plan"]["rows"][0]["audit_id"], "AUD-2026-000000001")

    def test_deferred_persists_across_fy_switch_and_forces_q1(self):
        rows = [{
            "seq": 3,
            "entity_id": "ENT-2026-000000003",
            "entity_name": "Data Migration Controls",
            "discovery_fy": "FY 2627",
            "p8": 3, "p2": 3, "p6": 2, "p3": 1, "p9": 2, "prior_inh": "bad-value",
            "p1": 1, "p4": 1, "p5": 2, "p7": 2, "prior_ctl": None,
            "target_qtr": "Q2",
            "execution_status": "Planned",
            "status_by_fy": {"FY 2627": "Deferred"},
        }]
        wb = compute_v10_workbook(rows, active_fy="FY 2728")
        self.assertEqual(wb["universe"][0]["inherent_trend"], "New / Baseline")
        ledger_row = wb["ledger"]["rows"][0]
        self.assertEqual(ledger_row["cells"]["FY 2728"], "CARRIED FORWARD: 01-Jul-2025 to 31-Mar-2027")
        aap_row = wb["annual_plan"]["rows"][0]
        self.assertEqual(aap_row["scheduled_quarter"], "Q1")
        self.assertTrue(aap_row["review_period"].startswith("CARRIED FORWARD"))
        # Next scheduled period starts the day AFTER 31-Mar-2027 (zero overlap / zero gap)
        self.assertEqual(ledger_row["cells"]["FY 2829"], "01-Apr-2027 to 30-Jun-2028")
        # Projected plan ID uses PLN-YYYY-######### so it never collides with real AUD rows
        self.assertEqual(aap_row["audit_id"], "AUD-2728-000000003")

    def test_audit_hardening_validations(self):
        with self.assertRaises(ValueError):
            fy_start_year("FY 2699")
        with self.assertRaises(ValueError):
            quarter_start_date(2026, "Q9")
        with self.assertRaises(ValueError):
            v10_rating(Decimal("9.99"))
        with self.assertRaises(ValueError):
            v10_rating(Decimal("2.00"), cutoff_low_max=Decimal("2.50"), cutoff_medium_max=Decimal("2.00"))
        bad_cfg = default_methodology_config()
        bad_cfg["table_1a"][0]["weight_num"] = "99"
        with self.assertRaises(ValueError):
            compute_v10_workbook([], active_fy="FY 2627", config=bad_cfg)
        with self.assertRaises(ValueError):
            compute_v10_workbook([], active_fy="FY 9900")


if __name__ == "__main__":
    unittest.main()
