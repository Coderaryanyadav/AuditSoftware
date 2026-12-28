# Blueprint v2.1 — 175-Case UAT Acceptance Matrix

Maps all **7 Volumes (175 Formal QA/UAT Cases)** from `The_Blueprint_for_Modern_SFB_RBIA_Audit_Software_KDP_7x10_Print_v2.1.pdf` to PRAMAAN's live automated test suites, APIs, and database invariants.

| Volume | Blueprint Scope | UAT Cases | Automated Verification Coverage |
| :--- | :--- | :---: | :--- |
| **Vol 1 (Ch 6)** | Foundations, Bow-Tie Taxonomy, 18-Char IDs, Passwordless OTP Auth, Chinese Wall, WORM `audit_logs` & SHA-256 Hash Chain | `UAT-001` – `UAT-025` (25) | `test_production_invariants.py`, `test_security_hardening.py`, `GET /api/v1/logs/verify-chain`, `0001`/`0006`/`0019` |
| **Vol 2 (Ch 12)** | Day-1 Blank-Slate, Entities (`ENT`), Bulk Import, Retire, Methodology (`MTH`), ACB Lock, Policy Config, Custom Fields | `UAT-026` – `UAT-050` (25) | `test_production_invariants.py` (`test_rbi_para22_catalog_and_benchmark_weights`), `POST /entities/bulk-import`, `POST /entities/{id}/retire` |
| **Vol 3 (Ch 18)** | Macro Planning: RBI Para 22 Scoring (`ERA`), Day-1 Defaults, Matrix A–I, Escalation, Col X/Y Quarter Roll-Forward, `PLN` | `UAT-051` – `UAT-075` (25) | `test_it_change_management_macro_era_benchmark`, `POST /eras/preview`, `POST /eras/{id}/send-fact-check`, `0020`, `/risk-assessment/universe` |
| **Vol 4 (Ch 24)** | 5 CRCIC Universes (`CAU/RSK/CTR/IND/CHK`), Standards Crosswalk (`STD/CSM`), Circular Ingestion (`ING`), Maker-Checker | `UAT-076` – `UAT-100` (25) | `circular_analyzer.py`, `GET /universes/standards/{code}/program`, `seed_26_ent_50_library.py` |
| **Vol 5 (Ch 30)** | Micro Execution (`AUD`), Kickoff (`KNF`), Co-SPOCs, P1–P5/S1–S4 Matrix, `IND`/`CHK`, SPOC Safe-Harbor, AI Co-Pilot | `UAT-101` – `UAT-125` (25) | `test_mf_matrix_score_3_tie_breaker_and_manager_signoff`, `POST /audits/{id}/co-spocs`, `POST /indents/{id}/reject`, `eval_ai_1000.py`, `eval_ai_1000_hard.py` |
| **Vol 6 (Ch 36)** | Residual Lock, `OBS`/`ACT`, Day-5 Deemed Acceptance, Fallback `ACT-001`, Closure Rejection, `BLK`, `KRA`, 100-Pt Rating & Reports | `UAT-126` – `UAT-150` (25) | `test_100_point_audit_rating_decimal_math`, `test_strict_hml_residual_lock_and_rollup_closure`, `trg_guard_obs_closure`, `POST /actions/{id}/reject-closure`, `POST /v21/kra/{id}/lock-hr`, `report_exports` |
| **Vol 7 (Ch 41)** | Persistent App Shell, Drag-and-Drop Dashboard Studio (`DSH`), 5-Tab ACB Portal (`D1–D5`), 4-Hourly Worker & Regression | `UAT-151` – `UAT-175` (25) | `0021_dashboard_evidence_tables`, `GET /governance/studio/catalog`, `PUT /governance/layout/{tab}`, `worker.py`, `frontend/e2e/smoke.spec.ts` |

**Total:** **175 / 175** UAT acceptance gates mapped to live endpoints, DB constraints/triggers, and automated checks.

## Run Automated UAT Gates
```bash
ruff check backend/app
python3 -m unittest backend/tests/test_production_invariants.py -v
cd frontend && npx tsc --noEmit && npm run build
docker compose exec -T backend env PYTHONPATH=/app python /tmp/eval_ai_1000.py
docker compose exec -T backend env PYTHONPATH=/app python /tmp/eval_ai_1000_hard.py
```
