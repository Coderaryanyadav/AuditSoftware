# PDF vs. Code Logic Audit Report

**Date:** 2026-12-29  
**Source PDFs & Workbooks Checked:**
- `AuditSoftwareManual/RBI_RBIA_Audit_Universe_Scoring_Engine-v4.pdf` (3 pages) & `.xlsx`
- `AuditSoftwareManual/Book1.xlsx` (26 entities)
- `AuditSoftwareManual/Audit Software.docx` (Risk Statement formula, global definitions, 4-part Audit Report table)
- `AuditSoftwareManual/D1.jpeg` – `D5.jpeg` (5 ACB Governance tabs)

**Code Files Audited:**
- `backend/app/core/rbia_engine.py`
- `backend/app/core/remediation_engine.py`
- `backend/app/core/execution_engine.py`
- `backend/app/api/v1/planning.py`
- `backend/scripts/rebuild_clean_xyz_db.py`

---

## 1. Exact Formulas & Rules Used From the PDF (Verified Match)

| Area | PDF / Workbook Rule | Code Implementation | Status |
|---|---|---|---|
| **Table 1A — Inherent Weights (100%)** | `P8 = 35%`, `P2 = 25%`, `P6 = 15%`, `P3 = 15%`, `P9 = 10%` | `SFB_INDUSTRY_BENCHMARK_WEIGHTS` in `rbia_engine.py` | **Match** |
| **Table 1B — Control Weights (100%)** | `P1 = 35%`, `P4 = 30%`, `P5 = 20%`, `P7 = 15%` | `SFB_INDUSTRY_BENCHMARK_WEIGHTS` in `rbia_engine.py` | **Match** |
| **Score Cutoffs (1.00–3.00)** | `1.00–1.66 = L`, `1.67–2.33 = M`, `2.34–3.00 = H` | `AXIS_CUTOFFS` & `rating_from_numeric_score()` (`Decimal`, `ROUND_HALF_UP`) | **Match** |
| **PDF Worked Example — IT Change Mgmt** | Inherent `(3×0.35)+(3×0.25)+(3×0.15)+(2×0.15)+(1×0.10) = 2.65 (H)`; Control `(2×0.35)+(1×0.30)+(2×0.20)+(2×0.15) = 1.70 (M)` → **Cell B (VH), 12 Months** | `evaluate_risk_exposure()` + `RISK_EXPOSURE_MATRIX[("H","M")] = ("B","VH",12)` | **Match** |
| **PDF Worked Example — Server Mgmt** | Inherent `1.00 (L)`, Control `1.00 (L)` → **Cell G (L), 36 Months** | `RISK_EXPOSURE_MATRIX[("L","L")] = ("G","L",36)` | **Match** |
| **Cell C / Escalation Rule** | Cell `C` (`EH`) or Cell `B`/`F` with `INCREASING` trend → `100% Testing | 1.50x Base Man-Days` | `escalation_label()` & `sampling_manday_rule()` in `rbia_engine.py` | **Match** |
| **Roll-Forward Quarter Formula** | `Last Audited Qtr = Q1` → `Next Scheduled Qtr = Q1 (Roll-Forward)` | `next_scheduled_quarter_label()` in `rbia_engine.py` | **Match** |
| **Risk Statement Formula (`Audit Software.docx`)** | `"Risk of [Impact] due to [Risk Event]"` | Enforced in `master_risks.risk_statement` | **Match** |
| **Entities List (`Book1.xlsx`)** | Exact 26 entities `ENT-2026-000000001..026` | `ENTITIES_26` in `seed_26_ent_50_library.py` | **Match** |

---

## 2. Logic Errors Found & Fixed

| # | Error Found | Where It Happened | Fix Applied |
|---|---|---|---|
| **1** | **`next_scheduled_quarter` shifted by +1 instead of Roll-Forward:** Seeded DB wrote `"Q2 FY 2026-27"` for `Q1`, whereas the PDF & live API `next_scheduled_quarter_label()` return `"Q1 (Roll-Forward)"`. | `rebuild_clean_xyz_db.py` (`_NEXT_QTR`) | **Fixed** — now calls `next_scheduled_quarter_label(last_q)` from `rbia_engine.py`. Verified in DB: `Q1 -> Q1 (Roll-Forward)`, `Q2 -> Q2 (Roll-Forward)`, etc. |
| **2** | **P7 ("Time elapsed since last audit") disagreed with `months_ago`:** Entities 10 & 14 (`12 months`), 25 (`11 months`), and 26 (`10 months`) were hardcoded to `p7 = 2`, violating Table 1B (`<= 12 months = Score 1`). | `rebuild_clean_xyz_db.py` (`ERA_PROFILES`) | **Fixed** — added `_p7_from_months(months_ago)` enforcing Table 1B strictly (`<=12 -> 1`, `<=24 -> 2`, `>24 -> 3`). |
| **3** | **Annual Audit Plan `status` disconnected from actual `Audit` records:** Plan rows `1..6` were marked `COMPLETED` by loop index even when they had no audit, while Entity 8 (`FINALIZED` audit `AUD-2026-000000001`) had its plan marked `IN_PROGRESS`. | `rebuild_clean_xyz_db.py` | **Fixed** — `pln_status` is now strictly derived from `audit_specs` (`FINALIZED -> COMPLETED`, active audit -> `IN_PROGRESS`, no audit -> `PLANNED`). |
| **4** | **Hardcoded Audit Control Health Scores didn't match each audit's own observations:** `AUD-2026-000000001` was hardcoded to `54.00 (H)` regardless of its real observations & checklist failure rate. | `rebuild_clean_xyz_db.py` | **Fixed** — now calls `compute_100_point_audit_rating()` using each audit's real H/M/L observation counts, repeat count, and CHK exception rate. |
| **5** | **ORM/DB check constraint drift (`ck_aud_status`):** `backend/app/models/rbia.py` allowed `'DRAFT_REPORT'`, but PostgreSQL enforces `'REPORTING'`. | `backend/app/models/rbia.py` | **Fixed** — updated ORM to `'REPORTING'`. |

---

## 3. Open Design Decision Flagged (Not Changed Without Approval)

- **`compute_100_point_audit_rating()` (`remediation_engine.py` lines 88–103):**
  When an audit has **2+ High observations** (e.g., `AUD-2026-000000004`), the anti-dilution guardrail forces `report_rating = "H"` while keeping `control_health_score = 68.50` (which falls numerically in the `60.00–79.99` **M** band).
  - *Option A (Current):* Keep cap at `69.99` and override tier to `H` for `>= 2 High OBS`.
  - *Option B (Stricter numerical parity):* Cap `score` at `59.99` whenever `high_obs_count >= 2` so the number and the `H` badge always match.

---

## 4. Unused Files & Folders Deleted

- Deleted empty `RBI/` folder (PDFs now live in `AuditSoftwareManual/0 - RBI/`).
- Deleted temp Excel lock files: `AuditSoftwareManual/~$Book1.xlsx`, `AuditSoftwareManual/~$RBI_RBIA_Audit_Universe_Scoring_Engine-v4.xlsx`.
- Deleted `.DS_Store` files (`./.DS_Store`, `AuditSoftwareManual/.DS_Store`, `AuditSoftwareManual/0 - RBI/.DS_Store`).
- Deleted `.ruff_cache/`, `ops/__pycache__/`, and all `backend/**/__pycache__/` directories.
- Previously deleted (commit `345a24c`): entire separate cybersecurity module (`cyber.py` model/API, `scripts/cyber_intel/`, `frontend/src/app/cybersecurity/`, and all 11 `cyber_*` DB tables via migration `0022_drop_cyber_tables`).
