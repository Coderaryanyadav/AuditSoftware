"""Unit tests for v13.xlsx converted engine (`backend/app/core/v13_engine.py`)."""
from __future__ import annotations

import unittest
from datetime import date

from app.core.v13_engine import (
    CONTROL_PARAM_ORDER_V13,
    INHERENT_PARAM_ORDER_V13,
    compute_generator_kpis,
    fy_window,
    lifecycle_status_for_fy,
    prior_ra_tab_name,
    ra_tab_name,
)


class TestV13Engine(unittest.TestCase):
    def test_sequential_param_order(self) -> None:
        self.assertEqual(INHERENT_PARAM_ORDER_V13, (2, 3, 6, 8, 9))
        self.assertEqual(CONTROL_PARAM_ORDER_V13, (1, 4, 5, 7))

    def test_fy_window_and_tab_names(self) -> None:
        self.assertEqual(fy_window(2027), (date(2027, 4, 1), date(2028, 3, 31)))
        self.assertEqual(ra_tab_name("FY 2728"), "RA2728")
        self.assertEqual(prior_ra_tab_name(2026), "Baseline (FY 2526)")
        self.assertEqual(prior_ra_tab_name(2027), "RA2627")

    def test_lifecycle_eligibility(self) -> None:
        self.assertEqual(lifecycle_status_for_fy(None, None, 2027), ("Missing Discovery Date", False))
        self.assertEqual(lifecycle_status_for_fy(date(2028, 5, 1), None, 2027), ("Future (Post Plan FY)", False))
        self.assertEqual(lifecycle_status_for_fy(date(2026, 4, 1), date(2027, 3, 31), 2027), ("Sunset / Excluded", False))
        self.assertEqual(lifecycle_status_for_fy(date(2026, 4, 1), None, 2027), ("Active", True))

    def test_generator_kpis(self) -> None:
        universe = [
            {"is_sunset": False, "composite_rating": "EH", "execution_status": "Planned"},
            {"is_sunset": False, "composite_rating": "M", "execution_status": "Completed"},
            {"is_sunset": True, "composite_rating": "L", "execution_status": "Sunset"},
            {"is_sunset": False, "composite_rating": "H", "execution_status": "Deferred"},
        ]
        kpis = compute_generator_kpis(universe, [{"a": 1}, {"a": 2}], "FY 2728", 2027)
        self.assertEqual(kpis["master_entities"], 4)
        self.assertEqual(kpis["active_entities"], 3)
        self.assertEqual(kpis["sunset_excluded"], 1)
        self.assertEqual(kpis["cell_c_eh"], 1)
        self.assertEqual(kpis["completed_in_fy"], 1)
        self.assertEqual(kpis["deferred_carried_forward"], 1)
        self.assertEqual(kpis["scheduled_audits_due"], 2)


if __name__ == "__main__":
    unittest.main()
