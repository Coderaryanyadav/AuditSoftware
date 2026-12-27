# Architecture Guide — PRAMAAN

## High-Level System Architecture

```mermaid
flowchart LR
    U[Browser / Electron Wrapper] --> FE[Next.js 14 App Router :3000]
    FE -->|"HttpOnly Cookie + CORS/CSRF"| BE[FastAPI Backend :8000]
    BE --> PG[(PostgreSQL 16 :5432<br/>db_net internal)]
    BE --> FS[(rbia_uploads volume)]
    BE --> SMTP[Internal SMTP Relay]
    BE --> LLM[On-Prem LLM API]
```

## Network & Security Boundaries
- **Isolated `db_net`:** Frontend cannot reach PostgreSQL directly; only `backend` bridges to `postgres`.
- **Tier 1 Auth (Portal Users):** CSPRNG 6-digit Email-OTP hashed with HMAC-SHA256 (`secret_key`), `otp_ttl_minutes` / `otp_max_attempts` / `session_timeout_minutes` read live from `bank_policy_config` via `app.core.policy.policy_int`.
- **Tier 2 Auth (Auditees):** Neutral `GET /api/v1/auth/magic/{token}` prevents email-scanner pre-consumption; explicit human `POST /request-otp` → `POST /verify-otp` issues a strictly scoped session bound to one `target_record_id`.
- **Chinese Wall RBAC:** `require_audit_function` enforces `is_audit_function = TRUE`; `ACB_Board_ReadOnly` is restricted to `GET`-only; `Sys_Admin` is forced `is_audit_function = FALSE` and blocked from creating `HIA_CAE` users.
- **Upload Security:** All uploads pass `app.core.upload_guard.validate_upload` (size cap, MIME/magic-byte check, null-byte/control-char block, SSRF IP guards, fail-closed ClamAV hook).

## Backend Module Dependency Map
- `app/main.py` — FastAPI bootstrap, lifespan partition creator, middleware, router mounting, `/healthz` & `/readyz`.
- `app/api/deps.py` — Auth principal resolution, sliding session renewal, RBAC guards.
- `app/api/v1/` — 13 domain routers:
  - `auth`, `admin`, `audit_logs`, `automation`, `planning`, `governance`, `universes`, `execution`, `remediation`, `search`, `ai`, `upgrades`, `v21_workflows`.
- `app/core/` — Pure domain engines & shared infrastructure:
  - Engines: `rbia_engine.py`, `execution_engine.py`, `remediation_engine.py`, `report_builder.py`
  - Infra: `config.py`, `database.py`, `policy.py`, `ids.py`, `security.py`, `security_headers.py`, `audit_logger.py`, `upload_guard.py`, `email_service.py`, `llm_client.py`, `time_utils.py`.
- `app/models/` — SQLAlchemy 2.0 async ORM across 4 files (34 tables total including v2.1):
  - `foundation.py`, `rbia.py`, `modules.py`, `v21.py`.

## Universal 18-Character ID Architecture (26 Prefixes)
Pattern: `^[A-Z]{3}-\d{4}-\d{9}$` (PostgreSQL `SELECT ... FOR UPDATE` on `id_sequences`, annual reset):
- **Core (19):** `ENT`, `MTH`, `ERA`, `PLN`, `AUD`, `CAU`, `RSK`, `CTR`, `STD`, `CSM`, `ING`, `IND`, `CHK`, `OBS`, `ACT`, `RCA`, `USR`, `DSH`, `LOG`
- **v2.1 Additions (7):** `KNF`, `BLK`, `KRA`, `ESC`, `AFI`, `EXT`, `RVN`

## Audit Trail (WORM)
- `audit_logs` is monthly range-partitioned on `timestamp_utc`.
- `BEFORE UPDATE OR DELETE` and `TRUNCATE` triggers raise `WORM_VIOLATION`.
- Startup lifespan auto-creates the next 12 monthly partitions.
- Cold archival handled by `ops/archive_audit_logs.sh`.
