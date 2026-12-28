# Blueprint v2.1 vs. PRAMAAN — Complete Side-by-Side Feature Comparison

**Source PDF Analyzed:** `AuditSoftwareManual/The_Blueprint_for_Modern_SFB_RBIA_Audit_Software_KDP_7x10_Print_v2.1.pdf`  
**Scope:** 158 pages · 7 Parts · 42 Chapters · 26 Universal 18-Char IDs · 31 Core Tables (54 DDL statements incl. sub-tables/mappings) · 175 QA/UAT Cases  
**Codebase Verified Against:** `main` (`6299e9b`) — 53 live PostgreSQL tables, 26 ID prefixes in `backend/app/core/ids.py`, FastAPI + Next.js 15 App Router.

**Status Key:** `✅ YES` (implemented & wired) · `⚠️ PARTIAL` (core exists, specific sub-feature/DB trigger/UI piece missing) · `❌ NO` (not yet implemented)

---

## Executive Summary Scorecard

| Part | Blueprint Area | Status Overview |
| :--- | :--- | :--- |
| **Part I (Ch 1–6)** | Foundations, Bow-Tie Taxonomy, 26 IDs, Passwordless Auth, WORM Audit Logs | **Mostly Implemented** — missing SHA-256 `row_hash_sha256` hash chaining & dual DB role separation in Compose |
| **Part II (Ch 7–12)** | Day-1 Blank-Slate, Entities (`ENT`), Methodology (`MTH`), SLAs, Custom Fields | **Mostly Implemented** — missing Entity CSV bulk import & dedicated `lookup_thresholds` / `kra_penalty_bands` tables |
| **Part III (Ch 13–18)** | Macro Planning: RBI Para 22 Scoring (`ERA`), Matrix A–I, Annual Plan (`PLN`) | **Mostly Implemented** — missing `entity_parameter_scores` raw MIS evidence table & ERA fact-check email dispatch |
| **Part IV (Ch 19–24)** | 5 CRCIC Universes, Standards Crosswalk (`STD`/`CSM`), AI Circular Ingestion (`ING`) | **Implemented (with extras)** — upgraded PDF analyzer strips letterhead/TOC/footers/definitions; missing 1-click framework audit program export |
| **Part V (Ch 25–30)** | Micro Execution (`AUD`), 5-Role Kickoff (`KNF`), P1–P5/S1–S4 Matrix, `IND`/`CHK` | **Mostly Implemented** — missing `audit_co_spocs` / `audit_team_allocations` / ATC-ATR-ATCR snapshot tables & SPOC safe-harbor flags |
| **Part VI (Ch 31–36)** | Residual Lock, `OBS`/`ACT`, 5-Day Deemed Acceptance, `BLK`, `KRA`, 100-Pt Rating & Reports | **Mostly Implemented** — missing cosmetic closure rejection reason dropdown, `is_deemed_fallback_act` column, `hold_malus_flag` / `is_locked_for_hr`, and DB-level `guard_observation_closure` trigger |
| **Part VII (Ch 37–42)** | Persistent Shell, Drag-and-Drop Dashboard (`DSH`), 5-Tab ACB Portal (`D1–D5`), Runbook & Glossary | **Mostly Implemented** — missing drag-and-drop grid studio (`react-grid-layout`), `dashboard_custom_buckets`, and `report_exports` history table |

---

## PART I — Foundations, Taxonomy, 18-Char IDs & Passwordless Security (Ch 1–6)

| Blueprint v2.1 Feature (PDF Left Side) | PRAMAAN Implementation (Codebase Right Side) |
| :--- | :--- |
| **Ch 1.2–1.3 — Zero-Subjectivity RBIA Philosophy & Six Laws** (strict `H / M / L`, no `"Critical"` tier, `Decimal` math) | `✅ YES` — Enforced in `backend/app/core/remediation_engine.py`, `rbia_engine.py`, and guarded by `backend/tests/test_production_invariants.py`. |
| **Ch 1.4 — 7-Stage Audit Lifecycle & Dual-Matrix Separation** (Macro A–I vs. Micro P1–P5/S1–S4) | `✅ YES` — `rbia_engine.py` (3×3 Matrix A–I) and `execution_engine.py` (Magnitude × Frequency P1–P5/S1–S4) are strictly separated. |
| **Ch 1.5 — Functional Independence & Chinese Wall** (`is_audit_function=TRUE` vs `Sys_Admin`) | `✅ YES` — Enforced in `backend/app/api/deps.py` (`require_audit_function`, `require_admin_or_audit_function`) and `admin.py` (`create_user` blocks `Sys_Admin` from audit roles). |
| **Ch 2.2–2.4 — Bow-Tie Decomposition** (`CAU` → Risk Event + Consequence → `RSK` → `CTR`) | `✅ YES` — `master_causes`, `master_risks`, `master_controls`, with `0016_master_control_cause_fk.py` linking controls directly to causes. |
| **Ch 2.3 — Control Taxonomy** (`PREVENTIVE`/`DETECTIVE`/`CORRECTIVE`, `MANUAL`/`SEMI_AUTOMATED`/`AUTOMATED`) | `✅ YES` — Stored on `master_controls` and auto-classified by `backend/app/core/circular_analyzer.py`. |
| **Ch 3.1 — Modern Stack** (FastAPI + SQLAlchemy 2.0 + PostgreSQL 16 + Next.js App Router) | `✅ YES` — Backend Python 3.12 / FastAPI / async SQLAlchemy / Alembic / Postgres 16; Frontend Next.js 15 / React 18 / Tailwind / Zustand. |
| **Ch 3.2–3.3 — Universal 18-Char 100-Year ID Engine (`XXX-YYYY-000000001`) — 26 Prefixes** | `⚠️ PARTIAL` — `backend/app/core/ids.py` defines **26 prefixes** (`ENT, MTH, ERA, PLN, AUD, CAU, RSK, CTR, STD, CSM, ING, IND, CHK, OBS, ACT, RCA, USR, DSH, LOG, KNF, BLK, KRA, ESC, AFI, EXT, RVN`) via atomic `id_sequences`. Blueprint lists slightly different legacy prefixes (`PRM, LKP, CFD, EPS, PLI`) not used as separate sequence rows. |
| **Ch 3.4 — Relational Tagging (Zero ID Concatenation)** | `✅ YES` — Foreign keys used across PostgreSQL tables. |
| **Ch 3.5 — Smart Search UX & Copy-ID Ergonomics** | `✅ YES` — `GET /api/v1/search` (`search.py`) + `IdBadge.tsx` copy-to-clipboard component + `⌘K` global search bar in `AppShell.tsx`. |
| **Ch 4.1–4.2 — Zero-AD / Zero-SSO Passwordless Auth (Tier 1 Portal OTP + Tier 2 Scoped Magic Links)** | `✅ YES` — Zero `password` / `password_hash` columns anywhere; real async SMTP OTP (`auth.py`, `email_service.py`) + email-bot-safe `GET /auth/magic/{token}`. |
| **Ch 4.3 — Security Guardrails, Bot Defense, Rate Limiting & Session Hygiene** | `⚠️ PARTIAL` — `HttpOnly` + `SameSite=Strict` + sliding timeout + `SecurityHeadersMiddleware` + DB rate limiting + `magic_request_otp` SMTP-before-commit + single `DomainWhitelist` check + `llm_client` API key isolation. **Remaining:** remove dead in-memory `_rate_buckets` helper & harden Origin-less CSRF for non-local deploys. |
| **Ch 4.4 — 5-Role RBAC Matrix** (`HIA_CAE`, `Audit_Manager`, `Auditor`, `ACB_Board_ReadOnly`, `Sys_Admin`) | `✅ YES` — Enforced via `ck_users_role` constraint and `deps.py` (`ACB_Board_ReadOnly` restricted to `GET`). |
| **Ch 4.5 — Audit Staff Tenure (≥ 3 Years) Tracking** | `✅ YES` — `users.audit_tenure_start_date` is checked in `governance.py` (`D5`) dynamically against `staff_tenure_min_years` from `bank_policy_config`. |
| **Ch 5.1 — 12-Event Activity Coverage Matrix (`LOG`)** | `✅ YES` — `write_audit_log()` covers `CREATE`, `UPDATE`, `STATUS_CHANGE`, `APPROVE`, `LOCK`, `UPLOAD`, `DISPATCH`, `EXPORT`, `LOGIN`, `LOGIN_FAIL`, `LOGOUT`, `ACCESS_BLOCKED`, `AI_ACTION`, including `create_review_note` (`RVN`). `export_audit_logs_csv` builds CSV before logging `EXPORT`. |
| **Ch 5.2 — Layer 1: Dual DB Role Privilege Isolation (`rbia_migrator` vs `rbia_app`)** | `❌ NO` — `docker-compose.yml` still runs both `migrator` and `backend` using the same `POSTGRES_USER` (`rbia_app`). |
| **Ch 5.2 — Layer 2: `BEFORE UPDATE/DELETE/TRUNCATE` WORM Triggers** | `✅ YES` — Implemented in `0001_clean_production_schema.py` and `0006_worm_truncate_and_uniques.py`. |
| **Ch 5.2 — Layer 3: SHA-256 Hash Chaining (`row_hash_sha256`) + Verify Chain Button** | `✅ YES` — `0019_blueprint_v21_full_parity.py` adds `prev_row_hash` + `row_hash_sha256` on `audit_logs`, computed in `audit_logger.py` (`compute_log_row_hash`), verified via `GET /api/v1/logs/verify-chain`. |
| **Ch 5.3 — Monthly Range Partitioning + Cold Archival Script** | `✅ YES` — Partitioned by `RANGE (timestamp_utc)`, startup partition creation in `main.py`, `worker.py`, plus `ops/archive_audit_logs.sh`. |
| **Ch 5.4 — Audit Trail Viewer UI & CSV Export** | `✅ YES` — `frontend/src/app/admin/logs/page.tsx` + `GET /api/v1/logs/export.csv` with formula-injection escaping (`_csv_safe`). |

---

## PART II — Day-1 Setup: Entities (`ENT`), Methodology (`MTH`), SLAs & Custom Fields (Ch 7–12)

| Blueprint v2.1 Feature (PDF Left Side) | PRAMAAN Implementation (Codebase Right Side) |
| :--- | :--- |
| **Ch 7 — Day-1 Blank-Slate Onboarding & `bootstrap-hia` CLI** | `✅ YES` — `backend/app/cli.py` (`python -m app.cli bootstrap-hia`) + clean Alembic migrations. |
| **Ch 7 — Master Audit Universe (`ENT`)** (6 RBI entity types, flags: fraud-prone, AML/CFT, critical IT, outsourced) | `✅ YES` — `audit_entities` table, `planning.py`, `frontend/src/app/entities/page.tsx`. |
| **Ch 7 — Entity CSV Bulk Import (`POST /api/v1/entities/bulk-import`)** | `✅ YES` — Implemented in `planning.py` (`POST /planning/entities/bulk-import`, UTF-8 CSV, 2 MB cap, strict 6-type allowlist, WORM audit log). |
| **Ch 7 — Entity Retire Workflow (`POST /api/v1/entities/{id}/retire`)** | `✅ YES` — `is_retired`, `retired_at_utc`, `retired_reason` added in `0019`; `POST /planning/entities/{id}/retire` with `FOR UPDATE` + mandatory reason + WORM log. |
| **Ch 8 — RBIA Methodology Config & Weightage Engine (`MTH` & `PRM`)** | `✅ YES` — `rbia_methodologies`, `methodology_parameters`, `rbi_para22_catalog` (9 Para 22 params), `load-sfb-benchmark`, `PATCH /weights`, `clone`, `frontend/src/app/methodology/page.tsx`. |
| **Ch 9 — ACB Approval Locks (PDF Minutes + SHA-256)** | `✅ YES` — `upload_methodology_minutes()` saves PDF + `acb_minutes_sha256` and `lock_methodology()` locks `ACB_APPROVED_LOCKED`. |
| **Ch 9 — Configurable Policy Thresholds, 30/60/90 SLAs & KRA Bands** | `⚠️ PARTIAL` — Consolidated into versioned `bank_policy_config` (`0005`, `0009`, `0014`) + `frontend/src/app/admin/policies/page.tsx`. No separate `lookup_thresholds`, `kra_deduction_weights`, or `kra_penalty_bands` tables. |
| **Ch 10 — No-Code Custom Fields Builder** | `✅ YES` — `custom_field_definitions` table, `admin.py` (`/custom-fields`), `frontend/src/app/admin/custom-fields/page.tsx`. |

---

## PART III — Macro Audit Planning: RBI Para 22, Matrix A–I & Annual Plan (Ch 13–18)

| Blueprint v2.1 Feature (PDF Left Side) | PRAMAAN Implementation (Codebase Right Side) |
| :--- | :--- |
| **Ch 13 — Objective Inherent Risk Scoring (9 RBI Para 22 Parameters)** | `✅ YES` — Pure-`Decimal` scoring in `backend/app/core/rbia_engine.py`, `entity_risk_assessments` (`ERA-*`), `frontend/src/app/risk-assessment/page.tsx`. |
| **Ch 13 — Raw MIS Parameter Evidence Table (`entity_parameter_scores`)** | `✅ YES` — Table created in `0019_blueprint_v21_full_parity.py`; `POST /planning/eras/{id}/parameter-scores` stores raw MIS values & evidence refs per parameter. |
| **Ch 14 — Control Risk Assessment & Day-1 Unaudited Defaults** | `✅ YES` — Implemented in `rbia_engine.py` and `planning.py`. |
| **Ch 15 — 3×3 Risk Exposure Matrix (Cells A–I), Cell B/F → C Escalation & Dynamic Trends** | `✅ YES` — `rbia_engine.py` computes cells A–I, escalates worsening B/F to C, sets `mandatory_100_pct_testing`, rendered at `frontend/src/app/planning/matrix/page.tsx`. |
| **Ch 16 — Risk-Driven Annual Audit Plan (`PLN`), 12/24/36 Auto-Scheduler & Surprise Checks** | `✅ YES` — `annual_audit_plans`, `POST /planning/auto-generate-plan`, `GET /automation/ceiling-alerts`, `frontend/src/app/planning/page.tsx`. |
| **Ch 16 — Plan Item Deferral (`POST /api/v1/planning/plans/{id}/defer`)** | `✅ YES` — Implemented in `planning.py` (`FOR UPDATE`, mandatory justification, blocks `IN_PROGRESS`/`COMPLETED`, WORM audit log). |

---

## PART IV — Reusable CRCIC Universes, Standards Crosswalk & AI Ingestion (Ch 19–24)

| Blueprint v2.1 Feature (PDF Left Side) | PRAMAAN Implementation (Codebase Right Side) |
| :--- | :--- |
| **Ch 19 — 5 Reusable Master Universes (`CAU`, `RSK`, `CTR`, `IND`, `CHK`)** | `✅ YES` — `master_causes`, `master_risks`, `master_controls`, `master_indent_templates`, `master_checklist_templates`, `universes.py`, `frontend/src/app/universes/page.tsx`. |
| **Ch 20 — Multi-Standard Crosswalk (`STD` & `CSM`) — "Test Once, Comply Many"** | `✅ YES` — `standards_library`, `control_standard_mapping`, `GET /universes/standards/{framework_code}/program` (one-click framework audit program + gap flag), and fixed `crosswalk_deltas` (`supersedes_clause_id`). *(Note: `Regulations` nav tab kept hidden per user focus.)* |
| **Ch 21 — AI Regulatory-to-CRCIC Ingestion Engine (`ING`)** | `✅ YES` — `backend/app/core/circular_analyzer.py` + `POST /universes/ingestions/upload`. Upgraded to strip Devanagari letterhead, TOC dots, running page headers/footers, and definitions, extracting actionable `shall`/`must` obligations across up to 100 pages with `[A]`–`[Z]` auto-tagging and duplicate similarity check. |
| **Ch 22 — Human-in-the-Loop Staging Workbench & Maker-Checker Commit** | `✅ YES` — `ingestion_staging_items`, `PATCH /staging/{id}`, `POST /staging/{id}/status`, `bulk-commit`, `bulk-status`, strict uploader ≠ approver check, `frontend/src/app/ingestion/page.tsx`. |

---

## PART V — Micro Execution (`AUD`), Kickoff (`KNF`), 5-Role Ownership & AI Co-Pilot (Ch 25–30)

| Blueprint v2.1 Feature (PDF Left Side) | PRAMAAN Implementation (Codebase Right Side) |
| :--- | :--- |
| **Ch 25 — Launching Audit Engagements (`AUD`) & Scope Workspace** | `✅ YES` — `audits`, `audit_scope_risks`, `execution.py`, `frontend/src/app/audits/page.tsx`. |
| **Ch 25.3 — Technical / External Co-SPOCs (`audit_co_spocs`)** | `✅ YES` — `audit_co_spocs` table added in `0019`; `GET/POST /audits/{audit_id}/co-spocs` in `execution.py` with `FINALIZED` guard & WORM logging. |
| **Ch 26 — 5-Role Kickoff Nomination (`KNF`), 72h SLA & 48h Wrong-Tag Flag** | `✅ YES` — `kickoff_nominations` (`0008`), `v21_workflows.py` now enforces `Audit_Manager`/`HIA_CAE`/matching `dept_head_email` ownership checks on `respond` and `wrong-tag`. |
| **Ch 27 — Per-Audit Risk Prioritisation Matrix (P1–P5 / S1–S4) & M × F Math + Manager Sign-Off** | `✅ YES` — `backend/app/core/execution_engine.py`, `POST /scope-risks`, `PATCH /residual`, `POST /sign-off`. |
| **Ch 28 — Fieldwork Execution (`IND` → `CHK`), SHA-256 Uploads & Magic Links** | `✅ YES` — `audit_indents`, `audit_checklists`, `validate_upload`, bulk dispatch (`automation.py`), `seal_artifact()` in `execution.py`. |
| **Ch 28 — SPOC Safe-Harbor Protection & Standardized IND Rejection Reason Dropdown** | `✅ YES` — `indent_rejection_count` + `last_indent_rejection_reason` added in `0019`; `POST /audits/{id}/indents/{ind_id}/reject` enforces `CONTROL_OWNER_BAD_DATA` / `SPOC_NO_BASIC_CHECK` / `INCOMPLETE_POPULATION` / `WRONG_PERIOD_EVIDENCE`. |
| **Ch 28 — AI Co-Pilot (`/draft-crcic`, `/refine-map`)** | `✅ YES` — `ai.py` + `llm_client.py` (plus upgraded local RAG AI Assistant at `/ai-assistant`). |

---

## PART VI — Residual Lock, `OBS`/`ACT`, Deemed Acceptance, `BLK`, `KRA` & Reports (Ch 31–36)

| Blueprint v2.1 Feature (PDF Left Side) | PRAMAAN Implementation (Codebase Right Side) |
| :--- | :--- |
| **Ch 31 — Post-Fieldwork Residual Risk Engine & Anti-Override Lock** | `✅ YES` — `validate_residual_risk_change()` in `remediation_engine.py` blocks lowering residual risk when failed checklists or open observations exist. |
| **Ch 32 — Parent Observations (`OBS`), Dual Workpapers (Raising + Closure) & Maker-Checker Closure** | `✅ YES` — `observations`, `remediation.py`, `raising-workpaper`, `closure-workpaper`, owner ≠ verifier check. **Gap:** Workpaper uploads in `remediation.py` don't yet call `seal_artifact()`. |
| **Ch 32.2 — Day-5 Deemed Acceptance (`OPEN_DEEMED_ACCEPTED`)** | `✅ YES` — Implemented in `v21_workflows.py` (`run_zero_stall_sweep`) and scheduled 4-hourly via `backend/app/worker.py`. |
| **Ch 32.4 — Live Aging, Overdue Buckets, Repeat Findings & Extension Abuse Watchlist** | `✅ YES` — `automation.py` (`/overdue-escalations`), `governance.py` (`D1`, `D4`), `enterprise.py` (`live_sla_alerts`), and `ai_analyst.py` all aligned on canonical `"VERIFIED_CLOSED"` status. |
| **Ch 33.1 — Automatic Fallback Child `ACT-001` at Day 5** | `✅ YES` — `run_zero_stall_sweep()` spawns a fallback `ACT` on `PENDING` observations and sets `is_deemed_fallback_act = TRUE` (`0019`). |
| **Ch 33.2 — 100% Roll-Up Closure Lock & Auto MAX Target Date** | `✅ YES` — Enforced both in Python (`remediation_engine.py`) and at the PostgreSQL layer via `trg_guard_obs_closure` trigger (`0019`). |
| **Ch 33.2 — Cosmetic Closure Gap Tracking (`closure_rejection_count` + Rejection Reason Dropdown)** | `✅ YES` — Columns added in `0019`; `POST /actions/{act_id}/reject-closure` enforces standardized reason enum (`INCOMPLETE_FIX`, `CONTROL_STILL_BYPASSABLE`, `INSUFFICIENT_PROOF`, `UNVERIFIED_POPULATION`, `WRONG_ENVIRONMENT_EVIDENCE`). |
| **Ch 33.4 — Root Cause Analysis (`RCA`) & Cause Universe Promotion** | `✅ YES` — `observation_rcas` + `POST /rcas/{id}/promote-cau` (now with category enum validation `422` + `FOR UPDATE` race lock). |
| **Ch 34.1 — Universal Blocker-Shift Engine (`BLK`)** | `✅ YES` — `blocker_shifts` + `POST /v21/blockers` (now verifies target `IND`/`OBS`/`ACT` exists) + maker-checker `verify`. |
| **Ch 34.2 — 5-Role HR Consequence Scorecard (`KRA`)** | `✅ YES` — `kra_scorecards` + pure-`Decimal` computation + policy thresholds (`0014`) + `hold_malus_flag`, `is_locked_for_hr`, `locked_by_email`, `locked_at_utc` (`0019`) + `POST /v21/kra/{id}/lock-hr` + `GET /v21/kra/export.csv`. |
| **Ch 34 — 100-Point Control Health Score + Anti-Dilution Cap + PPTX / DOCX / PDF Reports** | `✅ YES` — `compute_100_point_audit_rating()` (pure `Decimal`), `report_builder.py` (16:9 widescreen PPTX with native charts, styled A4 ReportLab Platypus PDF with vector charts, DOCX). |
| **Ch 35 — Dedicated `report_exports` Audit Registry Table** | `✅ YES` — `report_exports` table created in `0019` and populated with SHA-256 hash on every `download_audit_report` call. |

---

## PART VII — Drag-and-Drop 5-Tab ACB Portal (`D1–D5`), ERD, Runbook & Back Matter (Ch 37–42)

| Blueprint v2.1 Feature (PDF Left Side) | PRAMAAN Implementation (Codebase Right Side) |
| :--- | :--- |
| **Ch 37 — Persistent App Shell (Sidebar, Header, FY Selector, `⌘K`, TTL Clock)** | `✅ YES` — `frontend/src/components/AppShell.tsx` (sticky sidebar, topbar, Notification Bell, FY switcher, session TTL countdown). |
| **Ch 37 — 12-Col Drag-and-Drop Dashboard Studio (`DSH`), `dashboard_tabs`, `dashboard_widgets`, `dashboard_custom_buckets`** | `⚠️ PARTIAL` — `dashboard_layouts` stores per-user and HIA-locked official JSON layouts (`GET/PUT/DELETE /governance/layout/{tab}`, `POST /lock-official`). **Missing:** Interactive drag-and-drop grid canvas UI and separate `dashboard_tabs` / `dashboard_widgets` / `dashboard_custom_buckets` tables. |
| **Ch 38 — 5-Tab ACB Governance Portal (`D1–D5`) + 5-Slide PPTX / 5-Page PDF Board Pack** | `✅ YES` — `governance.py` + `frontend/src/app/governance/page.tsx` + widescreen PPTX & styled PDF exports. `D5` filters by `financial_year` and reads `staff_tenure_min_years` dynamically; `D2` uses pure `Decimal`. |
| **Ch 40.3 — Production Runbook: 4-Hourly Zero-Stall Worker & Backup/Restore/Archive Scripts** | `✅ YES` — `backend/app/worker.py` (4-hour loop), `ops/backup_postgres.sh`, `ops/restore_postgres.sh`, `ops/archive_audit_logs.sh`. |
| **Ch 41 — End-to-End UAT / Verification & Golden Thread** | `⚠️ PARTIAL` — `backend/tests/test_production_invariants.py`, `test_live_api_integration.py`, `test_security_hardening.py`, `backend/scripts/seed_xyz_bank.py`, and `frontend/e2e/smoke.spec.ts` cover core invariants & flows, **not** all 175 numbered UAT cases from the book. |

---

## Extra Features Built in PRAMAAN (Beyond Blueprint v2.1)

These capabilities are live in PRAMAAN even though they are **not** in the Blueprint v2.1 PDF:
- **Chapter V Cybersecurity Intelligence Dataset (`A–Z`):** 11 dedicated `cyber_*` tables (`0015_cyber_chapter_v_intelligence.py`), 6,500+ linked causes/risks/controls/checklists, `/cybersecurity` UI.
- **Local Zero-Hallucination AI Assistant (`/ai-assistant`):** `ai_doc_chunks`, `ai_chat_threads`, `ai_chat_messages`, PostgreSQL Hybrid RAG (`tsvector` + TF-IDF + RRF + LM Studio embedding rerank), rolling context compression, SSE streaming, live PostgreSQL analytics (`ai_analyst.py`), verified **2000/2000 (100.0%)** across standard + hard adversarial benchmarks (`eval_ai_1000.py`, `eval_ai_1000_hard.py`).
- **AES-256-GCM + AAD Evidence Vault (`evidence_vault.py`):** Encrypted at-rest artifact sealing and tamper verification.
- **Electronic Evidence Integrity Certificate PDF (`pdf_layout.py`):** Downloadable SHA-256 certificate per `IND-*`.
- **Audit Closure Readiness Scorecard (`readiness_engine.py`) & Relationship Graph (`rbia_graph.py`):** Exposed via `enterprise.py` (currently hidden from nav per user focus).
- **Cross-Platform Desktop Wrapper (`/desktop`):** Electron + `electron-builder` macOS `.dmg` wrapper.
- **Dual Startup Scripts:** Docker (`run_docker_xyz.command`) + Native Local (`run_local_xyz.command`) with Mailpit fake SMTP.
