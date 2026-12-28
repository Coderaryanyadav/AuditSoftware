# AuditSoftwareManual — Alignment & Clean-Slate Status

**Last Updated:** 2026-12-29  
**Alembic Head:** `0022_drop_cyber_tables`  
**Unified Seed Script:** `backend/scripts/rebuild_clean_xyz_db.py`  
**Financial Year:** `FY 2026-27` (XYZ Bank)

---

## 1. Source Documents Reviewed

| File in `AuditSoftwareManual/` | Role / Authority | Status in PRAMAAN |
|---|---|---|
| `Book1.xlsx` | Exact 26 Auditable Entities (`ENT-2026-000000001..026`) | **Exact Match** — seeded identically in `audit_entities` |
| `Audit Software.docx` | Risk Statement formula (`Risk of [Impact] due to [Risk Event]`), ISO 31000 / IIA / COSO / BCBS / RBI definitions, 4-part Audit Report table | **Exact Match** — enforced across `master_risks`, `observations`, and `observation_rcas` |
| `RBI_RBIA_Audit_Universe_Scoring_Engine-v4.xlsx` / `.pdf` | Table 1A Inherent weights (`P8 35%, P2 25%, P6 15%, P3 15%, P9 10%`), Table 1B Control weights (`P1 35%, P4 30%, P5 20%, P7 15%`), 3×3 Matrix Cells A–I, cutoffs `1.66 / 2.33`, Quarter Roll-Forward | **Exact Match** — `MTH-2026-000000001` locked + `/risk-assessment/universe` + 26 ERAs spanning all 9 cells A–I |
| `D1.jpeg` – `D5.jpeg` | 5 ACB Governance Dashboard Tabs: Observations & Aging, Audit Plan & Coverage, Risk Posture (A–I Matrix), Systemic RCA & Repeats, RBI Compliance & Resources | **Aligned & Data-Backed** — all 5 tabs now query unified 26-entity data on `/governance` |
| `The_Blueprint_for_Modern_SFB_RBIA_Audit_Software_KDP_7x10_Print_v2.1.pdf` | v2.1 Zero-Stall, KNF/BLK/KRA, WORM hash chain, Dashboard Studio, 175 UAT cases | **Tracked** — see `BLUEPRINT_V21_FEATURE_COMPARISON.md` & `docs/BLUEPRINT_V21_UAT_175_MATRIX.md` |
| `0 - RBI/*.pdf` + `0 - RBI/RBIA/*.pdf` | 9 official RBI circulars & RBIA guidance PDFs | **Indexed** — `rag_engine.py` updated to recursively index `AuditSoftwareManual/0 - RBI` (447 PDF chunks live) |

---

## 2. Changes Completed in This Rebuild

1. **Removed Separate Cybersecurity Module Completely**
   - Deleted `backend/app/models/cyber.py`, `backend/app/api/v1/cyber.py`, `backend/scripts/cyber_intel/`, and `frontend/src/app/cybersecurity/`.
   - Removed `cyber` router from `backend/app/main.py` and `Cyber*` exports from `backend/app/models/__init__.py`.
   - Added and applied migration `0022_drop_cyber_tables` dropping all 11 `cyber_*` tables cleanly.
   - Updated `universes/page.tsx` filter label from `"Filter by Cybersecurity Domain A–Z"` → `"Filter by Domain A–Z"`.
2. **Fixed ORM / DB Schema Drift**
   - Fixed `ck_aud_status` in `backend/app/models/rbia.py` from `'DRAFT_REPORT'` → `'REPORTING'` to match PostgreSQL's check constraint.
3. **Unified Clean-Slate Database Rebuild (`backend/scripts/rebuild_clean_xyz_db.py`)**
   - Cleared all legacy/scattered transactional, universe, planning, execution, remediation, and AI cache tables while keeping WORM `audit_logs` intact.
   - Re-seeded one consistent graph:
     - `audit_entities`: **26** (`ENT-2026-000000001..026`)
     - Master Library: **50 × 5** (`CAU`, `RSK`, `CTR`, `IND`, `CHK` templates)
     - `rbia_methodologies`: **1** (`MTH-2026-000000001`, `ACB_APPROVED_LOCKED`)
     - `entity_risk_assessments`: **26** (all 9 Cells A–I populated: A=2, B=4, C=5, D=3, E=4, F=1, G=3, H=2, I=2)
     - `entity_parameter_scores`: **234** (26 × 9 Para 22 parameters)
     - `annual_audit_plans`: **26** (`FY 2026-27`, Q1–Q4)
     - `audits`: **12** (`6 FINALIZED`, `1 REPORTING`, `3 FIELDWORK`, `2 SCOPING`)
     - `audit_scope_risks` / `audit_indents` / `audit_checklists`: **12 each**
     - `observations` / `action_plans` / `observation_rcas`: **12 each** (H/M/L spread across D1 aging buckets)
     - `ai_doc_chunks`: **773** (`447` RBI PDF, `250` Library, `48` Audits, `28` Governance)

---

## 3. Ongoing Refinement Checklist

- [ ] **D1–D5 Visual Parity Polish:** Side-by-side layout tune of `/governance` tabs against `D1.jpeg`–`D5.jpeg` (KPI badge placement, stacked H/M/L bars, aging bucket ordering).
- [ ] **Planning & Audits Screen Density:** Ensure `/planning` and `/audits` tables share consistent column alignment, `tabular-nums`, and status badge colors.
- [ ] **Export Formatting Verification:** Re-run DOCX, PPTX, and PDF exports against the rebuilt 26-entity dataset and inspect visual spacing.
- [ ] **Legacy File Hygiene:** Decide whether to remove untracked `~$*.xlsx` temp lock files in `AuditSoftwareManual/` and whether to remove the old empty `RBI/` folder from Git.
