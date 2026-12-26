# SFB RBIA Platform — Phase 1 Architecture

## Repository Layout
- `/backend` — Python 3.12+ FastAPI, SQLAlchemy 2.0 (async), Alembic migrations, Pydantic v2, PostgreSQL 16
- `/frontend` — Next.js 14 (App Router), React 18, TypeScript, Tailwind CSS, Zustand
- `/docs` — Architecture & API specification

## Core Security & Regulatory Invariants
1. **Universal 18-Character IDs**: Every core table uses a 64-bit `BIGINT` internal primary key (`id`) and a unique `display_id CHAR(18)` matching `^[A-Z]{3}-\d{4}-\d{9}$`. Sequence generation uses PostgreSQL `SELECT ... FOR UPDATE` row-level locking on `id_sequences` resetting annually per prefix (`ENT`, `MTH`, `ERA`, `PLN`, `AUD`, `CAU`, `RSK`, `CTR`, `STD`, `CSM`, `ING`, `IND`, `CHK`, `OBS`, `ACT`, `RCA`, `USR`, `DSH`, `LOG`).
2. **Zero Passwords**: No `password_hash` column exists anywhere in the schema. Tier 1 authentication uses CSPRNG 6-digit OTPs hashed with SHA-256 (5-min TTL, max 3 failed attempts, 3 req / 15 min rate limit per email/IP) and `HttpOnly`, `Secure`, `SameSite=Strict` cookies with 30-min sliding inactivity timeout.
3. **Email-Bot Protection (Tier 2 Magic Links)**: `GET /api/v1/auth/magic/{token}` returns a neutral landing payload without consuming the token or dispatching an OTP. Only an explicit human `POST /request-otp` → `POST /verify-otp` issues a strictly scoped session bound to a single `target_record_id`.
4. **Functional Chinese Wall & RBAC**: FastAPI dependency guards enforce `is_audit_function = TRUE` for internal audit routes, `403` for scoped auditees outside their `target_record_id`, and `GET`-only restrictions for `ACB_Board_ReadOnly`.
5. **Immutable Partitioned Audit Trail**: `audit_logs` is partitioned by `RANGE (timestamp_utc)` (monthly partitions). Alembic migration `0001_phase1_core_foundation` executes `REVOKE UPDATE, DELETE, TRUNCATE ON audit_logs FROM PUBLIC;` and installs a `BEFORE UPDATE OR DELETE` trigger raising `WORM_VIOLATION`.
6. **Math & Time Discipline**: Scores/weights use Python `Decimal` and PostgreSQL `NUMERIC`. Timestamps are stored as UTC `TIMESTAMPTZ` and rendered in IST (`Asia/Kolkata`).
