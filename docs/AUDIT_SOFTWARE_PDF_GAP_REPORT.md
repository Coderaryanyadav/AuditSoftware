# `AuditSoftware.pdf` (251 Pages) — Section-by-Section Gap Report

**Source Document:** `AuditSoftwareManual/AuditSoftware.pdf` (251 pages, exported Google Search AI Mode requirements notebook; no embedded PDF outline/bookmarks).  
**Master SRS Summary Located At:** Pages 232–247 (Sections 1–7).  
**Verified Against:** `main` (`3fc9ade`), Alembic head `0022_drop_cyber_tables`.

---

## 1. Section-by-Section Verification Matrix

| PDF Section (Pages) | Requirement Summary | Codebase Status | Exact Evidence / Gap |
|---|---|---|---|
| **Dual Matrix Architecture** (p.1–5, 17–19) | Separate Macro **Risk Exposure Matrix (Cells A–I)** from Micro **Risk Prioritisation Matrix (P1–P5 / S1–S4)**. | **MATCH** | `rbia_engine.py` (`RISK_EXPOSURE_MATRIX`) and `execution_engine.py` (`MF_MATRIX`) are strictly separated. |
| **RBI Para 51J & 51K Baseline** (p.6–8, 232) | Independence, Chinese Wall, 3-year tenure, 36-month ceiling, outsourced BC coverage, fraud/AML/IT flags. | **MATCH** | `deps.py` (`require_audit_function`), `audit_entities` flags, `governance.py` (`D2`/`D5`). |
| **Sec 2.1 — Day-1 Greenfield Onboarding** (p.236) | Zero preloaded demo data in app code; `bootstrap-hia` CLI. | **MATCH** | `backend/app/cli.py` (`bootstrap-hia`). |
| **Sec 2.2 — Relational ID Standard** (p.236) | Clean sequential `PREFIX-YYYY-000000001` IDs, zero ID concatenation. | **MATCH** | `backend/app/core/ids.py` (26 prefixes via `id_sequences` + PostgreSQL sequence for `LOG`). |
| **Sec 3.1 — Inherent Axis Weights (100%)** (p.238) | `P8=35%, P2=25%, P6=15%, P3=15%, P9=10%`. | **MATCH** | `SFB_INDUSTRY_BENCHMARK_WEIGHTS` in `rbia_engine.py`. |
| **Sec 3.2 — Control Axis Weights (100%)** (p.238) | Older SRS draft says `P1=40%, P4=25%, P5=20%, P7=15%`. | **SUPERSEDED (v4)** | Newer `RBI_RBIA_Audit_Universe_Scoring_Engine-v4.pdf/.xlsx` uses **`P1=35%, P4=30%, P5=20%, P7=15%`** — code follows v4. |
| **Sec 3.3–3.4 — Cutoffs & Matrix A–I** (p.239–240) | `1.00–1.66 = L`, `1.67–2.33 = M`, `2.34–3.00 = H`; Cells A–I cycles `12m / 24m / 36m`. | **MATCH** | `AXIS_CUTOFFS`, `RISK_EXPOSURE_MATRIX` (`Decimal`, `ROUND_HALF_UP`). |
| **Sec 4.1–4.2 — Bow-Tie & M×F P1–S4** (p.240–242) | `CAU -> RSK -> CTR`; `M×F = 1..9`, Pink `P1–P5` (manager sign-off) vs. White `S1–S4`. | **MATCH** | `execution_engine.py`, `master_causes/risks/controls`. |
| **Sec 4.3 — Residual Risk Anti-Override Lock** (p.243) | Cannot lower residual below inherent while `CHK FAIL` or `OBS` open. | **MATCH** | `validate_residual_risk_change()` in `remediation_engine.py`. |
| **Sec 5.1–5.2 — 1:1 H/M/L & 4-Pillar Report** (p.243) | Strictly `H / M / L` (no Critical tier); Observation, Full Risk Statement, Impact, Confirmed RCA. | **MATCH** | `validate_severity_hml()`, `report_builder.py`. |
| **Sec 5.3 — 100-Pt Control Health Score** (p.244–245) | `-15 H`, `-5 M`, `-1 L`, `-5 Repeat`, `-0.50 per 1% CHK fail`. | **2 GAPS FOUND** | **(1)** PDF p.244 caps CHK fail penalty at **`-25.00 pts`**; code (`remediation_engine.py:81`) is **uncapped**.<br>**(2)** PDF p.245 caps rating at `H` for **`≥ 3 H OBS`**; code (`remediation_engine.py:98`) forces `H` for **`≥ 2 H OBS`**. |
| **Sec 6 — 5-Tab Governance Portal (`D1–D5`)** (p.245–246) | Metadata tables (`dashboard_tabs`, `dashboard_widgets`, `dashboard_custom_buckets`), Navy Shell, 5-Slide PPTX/PDF export, D1–D5 widgets. | **PARTIAL (UI GAPS)** | Metadata tables added (`0021`), Drag & Drop Studio live, PPTX/PDF export live. See Section 2 below for minor widget gaps vs `D1.jpeg`–`D5.jpeg`. |
| **Sec 7 — Relational Schema (23 Core Tables)** (p.246–247) | Governance, Macro Planning, Execution, Remediation, Dashboard tables. | **MATCH (Expanded)** | 50+ normalized PostgreSQL tables (separate `cyber_*` tables removed via `0022_drop_cyber_tables`). |

---

## 2. Exact `D1–D5` Visual Parity Gaps (vs. `D1.jpeg`–`D5.jpeg`)

| Tab | Already Built on `/governance` | Remaining Minor Visual Gaps vs. JPEG |
|---|---|---|
| **D1 — Observations & Aging** | KPI cards (`Total Open`, `Open H/M/L`, `Overdue > 60d`, `Dept Heads`), stacked H/M/L bar by Dept Head, 4-bucket Overdue Aging column chart. | Add bottom reconciled **Open Observations Aging & Accountability Tracker** table and `Last Quarter Raised` KPI label. |
| **D2 — Audit Plan & Coverage** | KPI cards (`Cell C 100%`, `36m Ceiling`, `Outsourced BC & Surprise`), Q1–Q4 Plan vs. Actual chart. | Add **Annual Audit Plan Execution %** KPI ring and **Coverage by Entity Type** horizontal bar breakdown. |
| **D3 — Risk Posture (A–I Matrix)** | Live 3×3 color-coded A–I Matrix + Closed Audit Report Ratings (`H/M/L`). | Add bottom **High-Rated Audits Escalation List** table. |
| **D4 — Systemic RCA & Repeats** | All 4 KPIs + Systemic Root Causes Pareto chart. | Add **Repeat Findings & Extensions by Dept** mini bar chart. |
| **D5 — RBI Compliance & Resources** | All 4 KPIs (`AFI/MAP %`, `Tenure ≥ 3y`, `Methodology Lock`, `Chinese Wall`) + SFB Progress bars. | Matches mockup closely; optional bottom escalations table. |

---

## 3. Role-Based Screen Access & Layouts

**Status: DONE (Commit `3fc9ade`, live in Docker):**
- `frontend/src/lib/rbac.ts` + `AppShell.tsx` + `login/page.tsx` + `governance/page.tsx`.
- `HIA_CAE` (full + `Lock Official`), `Audit_Manager` (no Admin), `Auditor` (collapsed sidebar default, no Admin/Board Report/Intelligence), `ACB_Board_ReadOnly` (Board Presentation read-only mode, no `+ New` or Studio), `Sys_Admin` (strictly `Users & Domains`, Chinese Wall banner).

---

## 4. Unused Files & Folders Cleanup Status

Deleted:
- `RBI/` (empty directory — all 9 PDFs live in `AuditSoftwareManual/0 - RBI/`)
- `.ruff_cache/`, `backend/.ruff_cache/`, `ops/__pycache__/`, all `backend/**/__pycache__/`
- `.DS_Store` files (root, `AuditSoftwareManual/`, `AuditSoftwareManual/0 - RBI/`)
- Excel lock files: `AuditSoftwareManual/~$Book1.xlsx`, `AuditSoftwareManual/~$RBI_RBIA_Audit_Universe_Scoring_Engine-v4.xlsx`
- `.agents/.gsd-staging/user-artifacts` (empty directory)
- Separate `cyber_*` module & 11 DB tables (`345a24c`, migration `0022_drop_cyber_tables`)
