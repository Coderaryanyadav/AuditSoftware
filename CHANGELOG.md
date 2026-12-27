# Changelog — PRAMAAN

All notable changes to PRAMAAN are documented here in accordance with [Semantic Versioning](https://semver.org/).

## [1.1.0] — 2026-12-27
### Added
- **v2.1 Zero-Stall & Consequence Governance Backend** (`backend/app/api/v1/v21_workflows.py`, `backend/app/models/v21.py`):
  - `KNF` Kickoff Nomination flow (72h SLA, wrong-tag flagging, Hour-73 deemed auto-fallback).
  - `BLK` Universal Blocker-Shift with Maker-Checker verification (`sla_clock_paused`).
  - `KRA` Pure-`Decimal` 0–100 HR Consequence Scorecard with consequence bands and appraisal caps.
  - 4-hourly zero-stall sweep (`POST /api/v1/v21/zero-stall/run`) executing Hour-73 KNF fallbacks, 48h wrong-tag reverts, and Day-5 `OPEN_DEEMED_ACCEPTED` + fallback `ACT-001` auto-spawn.
- **26 Universal 18-Char ID Prefixes** in `backend/app/core/ids.py` (`+ KNF, BLK, KRA, ESC, AFI, EXT, RVN`).
- **Alembic migration `0008_v21_zero_stall_and_kra`** (tables: `kickoff_nominations`, `blocker_shifts`, `kra_scorecards`).
- **Alembic migration `0007_fk_and_log_indexes`** (applied live in Docker).
- **Live DB policy helper** `backend/app/core/policy.py` wired into `backend/app/api/v1/auth.py`.
- **Standardized enterprise documentation suite:** `README.md`, `CHANGELOG.md`, `docs/{ARCHITECTURE,PROJECT_STRUCTURE,NAMING_CONVENTIONS,CONTRIBUTING,DEPENDENCIES,MIGRATION_GUIDE,API_DOCUMENTATION}.md`.

### Changed
- `execution.py`: Blocked `update_residual_risk` and `sign_off_scope_risk` on `FINALIZED` audits; reset `manager_signed_off` on residual risk change; fixed module-level import order.
- `auth.py`: `magic_refine_map` now returns `refined_map` as a string; OTP TTL, max attempts, and session timeout read from `bank_policy_config`.
- `planning.py`: `create_era` strictly requires `ACB_APPROVED_LOCKED` methodology (`409` otherwise).
- Cleared all `ruff check backend/app` findings (13/13).

## [1.0.0] — 2026-12-27
### Added
- Production-hardened FastAPI + PostgreSQL 16 + Next.js 14 + Electron RBIA platform.
- Migrations `0001` through `0006_worm_truncate_and_uniques`.
- Isolated Docker `db_net`, read-only container hardening, backup/restore/archival scripts in `ops/`.
- Generic bank naming (all bank-specific seed references removed).
