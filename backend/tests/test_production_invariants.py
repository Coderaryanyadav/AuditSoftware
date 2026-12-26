"""Standalone production invariant & RBI math UAT tests (no external DB required)."""
from __future__ import annotations

import os
import py_compile
import sys
import unittest
from datetime import date
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BACKEND = ROOT / "backend"
FRONTEND = ROOT / "frontend"
sys.path.insert(0, str(BACKEND))

from app.core.execution_engine import (  # noqa: E402
    check_p1_p5_manager_signoff,
    compute_inherent_magnitude,
    place_on_mf_matrix,
)
from app.core.rbia_engine import (  # noqa: E402
    RBI_PARA_22_PARAMETERS,
    SFB_INDUSTRY_BENCHMARK_WEIGHTS,
    evaluate_risk_exposure,
    validate_methodology_weights,
)
from app.core.remediation_engine import (  # noqa: E402
    calculate_parent_due_date,
    compute_100_point_audit_rating,
    validate_observation_closure,
    validate_residual_risk_change,
    validate_severity_hml,
)

FORBIDDEN_DEMO_STRINGS = [
    "Nashik Main Branch",
    "Pune Cluster",
    "Apex BC Services",
    "Rajeshwar Kulkarni",
    "SimulatedInbox",
    "Load Sample RBI Circular",
    "SAMPLE_CIRCULAR",
    "Core Banking & Switch Operations",
]


class TestCleanProductionStack(unittest.TestCase):
    def test_no_legacy_node_sqlite_mvp_at_root(self) -> None:
        for legacy in ("server", "src", "data", "database", "package.json", "vite.config.ts", "index.html"):
            self.assertFalse((ROOT / legacy).exists(), f"Legacy MVP artifact still exists: {legacy}")
        self.assertTrue((ROOT / "docker-compose.yml").is_file())
        self.assertTrue((ROOT / ".env.example").is_file())

    def test_all_backend_python_files_compile(self) -> None:
        py_files = list((BACKEND / "app").rglob("*.py")) + list((BACKEND / "alembic").rglob("*.py"))
        self.assertGreater(len(py_files), 10)
        for path in py_files:
            py_compile.compile(str(path), doraise=True)

    def test_zero_demo_data_and_zero_password_columns(self) -> None:
        scan_dirs = [BACKEND / "app", BACKEND / "alembic", FRONTEND / "src"]
        for d in scan_dirs:
            for path in d.rglob("*"):
                if not path.is_file() or path.suffix not in (".py", ".ts", ".tsx"):
                    continue
                text = path.read_text(encoding="utf-8")
                for forbidden in FORBIDDEN_DEMO_STRINGS:
                    self.assertNotIn(forbidden, text, f"Forbidden demo string '{forbidden}' in {path}")
                if d in (BACKEND / "app" / "models", BACKEND / "alembic"):
                    self.assertNotIn("password_hash", text, f"password_hash found in {path}")
                if path.suffix == ".py" and d == BACKEND / "app":
                    self.assertNotIn("float(", text, f"float() found in {path} — use Decimal")

    def test_real_smtp_and_llm_adapters(self) -> None:
        email_src = (BACKEND / "app" / "core" / "email_service.py").read_text(encoding="utf-8")
        llm_src = (BACKEND / "app" / "core" / "llm_client.py").read_text(encoding="utf-8")
        self.assertIn("aiosmtplib", email_src)
        self.assertIn("httpx", llm_src)
        self.assertIn("503", llm_src)

    def test_rbi_para22_catalog_and_benchmark_weights(self) -> None:
        self.assertEqual(len(RBI_PARA_22_PARAMETERS), 9)
        result = validate_methodology_weights(list(SFB_INDUSTRY_BENCHMARK_WEIGHTS.values()))
        self.assertTrue(result["is_valid"])
        self.assertEqual(result["inherent_sum"], Decimal("100.00"))
        self.assertEqual(result["control_sum"], Decimal("100.00"))

    def test_it_change_management_macro_era_benchmark(self) -> None:
        # Inherent: (8)=3x35%, (2)=3x25%, (6)=3x15%, (3)=2x15%, (9)=1x10% => 2.65 (H)
        # Control: (1)=2x35%, (4)=3x30%, (5)=1x20%, (7)=2x15% => 2.10 (M)
        res = evaluate_risk_exposure(
            [(3, Decimal("35")), (3, Decimal("25")), (3, Decimal("15")), (2, Decimal("15")), (1, Decimal("10"))],
            [(2, Decimal("35")), (3, Decimal("30")), (1, Decimal("20")), (2, Decimal("15"))],
            prior_inherent_score=Decimal("2.50"),
            prior_control_score=Decimal("2.10"),
        )
        self.assertEqual(res.inherent_score, Decimal("2.65"))
        self.assertEqual(res.inherent_rating, "H")
        self.assertEqual(res.control_score, Decimal("2.10"))
        self.assertEqual(res.control_rating, "M")
        self.assertEqual(res.matrix_cell, "B")
        self.assertEqual(res.composite_rating, "VH")
        self.assertEqual(res.cycle_months, 12)
        self.assertEqual(res.inherent_trend, "INCREASING")
        self.assertTrue(res.escalated_to_cell_c)
        self.assertTrue(res.mandatory_100_pct_testing)

    def test_mf_matrix_score_3_tie_breaker_and_manager_signoff(self) -> None:
        self.assertEqual(compute_inherent_magnitude(1, 3, 2, 1, 2), 3)
        p4 = place_on_mf_matrix(3, 1)
        s2 = place_on_mf_matrix(1, 3)
        self.assertEqual((p4.matrix_cell, p4.zone, p4.risk_score), ("P4", "PINK", 3))
        self.assertEqual((s2.matrix_cell, s2.zone, s2.risk_score), ("S2", "WHITE", 3))

        unsigned = check_p1_p5_manager_signoff([
            {"risk_display_id": "RSK-2026-000000001", "inherent_matrix_cell": "P1", "manager_signed_off": False},
            {"risk_display_id": "RSK-2026-000000002", "inherent_matrix_cell": "S1", "manager_signed_off": False},
        ])
        self.assertEqual(unsigned, ["RSK-2026-000000001"])

    def test_strict_hml_residual_lock_and_rollup_closure(self) -> None:
        self.assertEqual(validate_severity_hml("h"), "H")
        with self.assertRaises(ValueError):
            validate_severity_hml("CRITICAL")

        with self.assertRaises(ValueError):
            validate_residual_risk_change(
                inherent_risk_score=9,
                new_residual_risk_score=6,
                has_failed_chk=True,
                has_open_obs=False,
            )
        # Allowed when no failed CHK and no open OBS (RSK-2: 4 -> 2)
        validate_residual_risk_change(
            inherent_risk_score=4,
            new_residual_risk_score=2,
            has_failed_chk=False,
            has_open_obs=False,
        )

        # 3 of 4 ACTs closed => must block
        actions = [
            {"status": "VERIFIED_CLOSED", "closure_workpaper_url": "/wp/1.pdf", "target_date": date(2026, 6, 1)},
            {"status": "VERIFIED_CLOSED", "closure_workpaper_url": "/wp/2.pdf", "target_date": date(2026, 6, 2)},
            {"status": "VERIFIED_CLOSED", "closure_workpaper_url": "/wp/3.pdf", "target_date": date(2026, 6, 3)},
            {"status": "OPEN", "closure_workpaper_url": None, "target_date": date(2026, 7, 15)},
        ]
        self.assertEqual(calculate_parent_due_date(actions), date(2026, 7, 15))
        with self.assertRaises(ValueError):
            validate_observation_closure(actions)

        # 4th ACT closes with workpaper => allowed
        actions[3]["status"] = "VERIFIED_CLOSED"
        actions[3]["closure_workpaper_url"] = "/wp/4.pdf"
        validate_observation_closure(actions)

    def test_100_point_audit_rating_decimal_math(self) -> None:
        res = compute_100_point_audit_rating(
            high_obs_count=1,
            medium_obs_count=0,
            low_obs_count=0,
            repeat_obs_count=0,
            chk_failure_rate_pct=Decimal("0.00"),
        )
        self.assertEqual(res["control_health_score"], Decimal("85.00"))
        # Anti-dilution cap: >=1 High OBS prevents rating from being L
        self.assertEqual(res["report_rating"], "M")


if __name__ == "__main__":
    unittest.main()
