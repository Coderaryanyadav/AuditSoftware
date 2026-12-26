# SENTINEL RBIA — Technology Stack & Build Guide

This document explains **how SENTINEL RBIA was built**, **every tool/library used**, and **why each decision was made**, so any developer or AI assistant can immediately understand and extend the system.

---

## 1. Architecture Overview

SENTINEL RBIA is a **single unified full-stack web application** orchestrated via Docker Compose:

- **Frontend (`/frontend`)**: Next.js 14 (App Router), React 18, TypeScript (`strict`), Tailwind CSS, Zustand, `IBM Plex Sans` + `JetBrains Mono` (`next/font/google`).
- **Backend (`/backend`)**: Python 3.12, FastAPI, SQLAlchemy 2.0 (async), `asyncpg`, Alembic migrations, Pydantic v2 (`pydantic-settings`, `email-validator`).
- **Database**: PostgreSQL 16 (`postgres:16-alpine`) with monthly partitioned `audit_logs`, WORM triggers, `NUMERIC` columns (zero floats), and `CHAR(18)` display IDs (`SELECT ... FOR UPDATE`).
- **Email Transport**: Real async SMTP via `aiosmtplib`. In local dev, `axllent/mailpit` runs on SMTP port `1025` with a webmail inbox at `http://localhost:8025`.
- **AI Adapter**: Real HTTP client (`httpx`) to a configurable `LLM_BASE_URL` (private/on-prem Ollama, vLLM, or zero-data-retention API). Returns HTTP `503` if unconfigured—never generates fake/mock AI responses.
- **Report Generators**: `python-pptx` (`.pptx`), `python-docx` (`.docx`), and `reportlab` (`.pdf`) generating real binary downloads.

---

## 2. How to Run Without Any AI Help

### macOS
1. Double-click **`start_rbia.command`** (or mount **`SENTINEL_RBIA.dmg`** and run it).
2. It automatically starts OrbStack / Docker Desktop if installed, creates `.env` if missing, runs `docker compose up --build -d`, waits for `http://localhost:8000/health`, and opens `http://localhost:3000`.

### Windows
1. Ensure Docker Desktop is running.
2. Double-click **`start_rbia.bat`**.
3. It creates `.env`, runs `docker compose up --build -d`, and opens `http://localhost:3000`.

### First-Time Admin Account Bootstrap
```bash
docker compose exec backend python -m app.cli bootstrap-hia \
  --email hia@yourbank.com --domain yourbank.com --name "Head of Internal Audit"
```

---

## 3. Core Design & Compliance Rules

1. **Zero Passwords**: No `password` or `password_hash` column exists anywhere. Tier 1 uses Email + 6-digit OTP (`HttpOnly`, `SameSite=Strict` cookie, 30-min inactivity timeout). Tier 2 uses email-bot-safe Scoped Magic Links + OTP.
2. **Universal 18-Character IDs**: Every module uses `BIGINT` internal PKs + unique `display_id CHAR(18)` (`XXX-YYYY-000000001`), resetting annually across 19 prefixes (`ENT`, `MTH`, `ERA`, `PLN`, `AUD`, `CAU`, `RSK`, `CTR`, `STD`, `CSM`, `ING`, `IND`, `CHK`, `OBS`, `ACT`, `RCA`, `USR`, `DSH`, `LOG`).
3. **Immutable WORM Audit Trail**: `audit_logs` is partitioned by `RANGE (timestamp_utc)` with `PRIMARY KEY (id, timestamp_utc)`, `REVOKE UPDATE, DELETE, TRUNCATE FROM PUBLIC`, and a `BEFORE UPDATE OR DELETE` trigger raising `WORM_VIOLATION`.
4. **Strict 3-Level Ratings**: Only `H`, `M`, `L` are permitted (no `"Critical"` tier).
5. **Pure `Decimal` / `NUMERIC` Math**: Zero `float(` calls inside `/backend/app`.
6. **Zero Demo / Seeded Data**: The database starts clean with only the 19 `id_sequences` prefixes and the 9 mandatory RBI Paragraph 22 parameter definitions (`0.00` weights).
