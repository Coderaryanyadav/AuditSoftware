# SENTINEL RBIA — AI Handoff & Architecture Summary

**Last Updated**: 2026-12-27  
**Domain**: Small Finance Bank (SFB) Risk-Based Internal Audit (RBIA) — RBI Directions 2026 (Paragraphs 51J, 51K, 18(3), 22)

---

## 1. Running Stack (Docker Compose — OrbStack)

Single unified production stack (legacy Node.js/Express/SQLite/Vite MVP was completely deleted).

| Service | Container | Image / Tech | Local URL / Port | Status |
| :--- | :--- | :--- | :--- | :--- |
| PostgreSQL 16 | `sfb_rbia_postgres` | `postgres:16-alpine` | `localhost:5432` | Healthy |
| Mailpit (SMTP test relay) | `sfb_rbia_mailpit` | `axllent/mailpit:latest` | SMTP `1025`, Webmail http://localhost:8025 | Healthy |
| FastAPI Backend | `sfb_rbia_backend` | Python 3.12, SQLAlchemy 2.0 async, Alembic, `asyncpg` | http://localhost:8000 (`/health`, `/docs`) | Up |
| Next.js 14 Frontend | `sfb_rbia_frontend` | Next.js 14.2.15 App Router, React 18, TypeScript, Tailwind, Zustand | http://localhost:3000 | Up |

### Key Commands
```bash
# Start / rebuild full stack
docker compose up --build -d

# Rebuild frontend only
docker compose up --build -d frontend

# Bootstrap first HIA_CAE user (idempotent)
docker compose exec backend python -m app.cli bootstrap-hia \
  --email hia@yourbank.com --domain yourbank.com --name "Head of Internal Audit"

# Run standalone backend invariant & RBI math tests
python3 -m unittest backend/tests/test_production_invariants.py -v

# Type-check frontend locally (node_modules is installed on host too)
cd frontend && npx tsc --noEmit
```

### Bootstrapped Test Login
- **User ID**: `USR-2026-000000001` (`HIA_CAE`)
- **Email**: `hia@yourbank.com` (`@yourbank.com` whitelisted)
- **OTP Inbox**: http://localhost:8025 (real SMTP delivery via `aiosmtplib` → `mailpit:1025`)

---

## 2. Repository Structure

```text
.
├── docker-compose.yml          # postgres, mailpit, backend (runs alembic upgrade head), frontend
├── .env / .env.example         # COOKIE_SECURE=false for local HTTP; SMTP_HOST=mailpit; LLM_BASE_URL optional
├── docs/
│   ├── ARCHITECTURE.md
│   ├── API_SPEC.md
│   └── DESIGN_SYSTEM.md        # Color tokens, IBM Plex Sans + JetBrains Mono, shared primitives
├── backend/
│   ├── Dockerfile              # CMD runs alembic upgrade head && uvicorn
│   ├── requirements.txt        # fastapi, sqlalchemy[asyncio], asyncpg, alembic, pydantic[email], aiosmtplib, httpx, python-pptx, python-docx, reportlab, pytest
│   ├── alembic.ini
│   ├── alembic/
│   │   ├── env.py              # Explicitly imports foundation, rbia, modules
│   │   └── versions/
│   │       ├── 0001_clean_production_schema.py   # 19 id_sequences (last_val=0), users (NO password), partitioned audit_logs + REVOKE + WORM_VIOLATION trigger
│   │       ├── 0002_rbia_modules_and_rbi_params.py # rbi_para22_catalog (9 params, 0.00 weights), ENT/MTH/ERA/PLN/AUD/OBS/ACT/DSH
│   │       └── 0003_universes_execution_rca.py   # CAU/RSK/CTR/IND/CHK/STD/CSM/ING/RCA tables
│   ├── app/
│   │   ├── main.py             # CORS (allow_credentials=True) + all v1 routers + /health
│   │   ├── cli.py              # bootstrap-hia CLI
│   │   ├── core/
│   │   │   ├── config.py       # Pydantic Settings (cookie_secure defaults False for dev)
│   │   │   ├── database.py     # Async SQLAlchemy engine & session
│   │   │   ├── security.py     # OTP hash, CSPRNG token, rate limit, HttpOnly cookie helpers
│   │   │   ├── email_service.py # Real aiosmtplib transport (start_tls only on port 587)
│   │   │   ├── llm_client.py   # Real httpx client to LLM_BASE_URL (HTTP 503 if unset/unreachable)
│   │   │   ├── ids.py          # CHAR(18) XXX-YYYY-000000001 generator using SELECT ... FOR UPDATE
│   │   │   ├── audit_logger.py # Append-only LOG writer
│   │   │   ├── rbia_engine.py  # Pure Decimal RBI Para 22 math, SFB benchmark, A-I matrix, trend escalation
│   │   │   ├── execution_engine.py # MAX rule, P1-S4 matrix (Score=3 tie-breaker: 3x1=P4, 1x3=S2)
│   │   │   ├── remediation_engine.py # Strictly H/M/L, residual lock, 100% roll-up lock, 100-pt rating
│   │   │   └── report_builder.py # Binary .pptx, .docx, .pdf generators
│   │   ├── models/             # foundation.py, rbia.py, modules.py, __init__.py
│   │   └── api/v1/             # auth.py, admin.py, audit_logs.py, planning.py, governance.py, universes.py, execution.py, remediation.py, search.py, ai.py
│   └── tests/
│       └── test_production_invariants.py # 9/9 passing standalone checks
└── frontend/
    ├── package.json            # next 14.2.15, react 18, zustand, react-grid-layout, tailwind
    ├── tailwind.config.ts      # Bound to --font-ibm-plex-sans & --font-jetbrains-mono
    └── src/
        ├── lib/api.ts          # apiFetch with credentials: "include"
        ├── store/authStore.ts  # Zustand session + persisted financialYear
        ├── components/
        │   ├── AppShell.tsx    # Dark-navy 7-item sidebar, contextual sub-tabs, + New dropdown, ⌘K search dropdown, auth gate, auto-logout TTL, mobile drawer
        │   ├── IdBadge.tsx     # Prefix-tinted copyable CHAR(18) ID chip
        │   └── ui/             # PageHeader.tsx, RatingBadge.tsx, EmptyState.tsx, Skeleton.tsx
        └── app/
            ├── layout.tsx      # IBM Plex Sans + JetBrains Mono via next/font/google
            ├── globals.css     # Canvas #F5F7FA, focus-visible rings, prefers-reduced-motion
            ├── page.tsx        # One-glance Dashboard + auto-hiding Setup Wizard modal + collapsible 19-prefix table
            ├── login/page.tsx  # Split-screen dark-navy passwordless OTP login
            ├── magic/[token]/page.tsx # Email-bot-safe neutral landing + explicit OTP request
            ├── governance/page.tsx    # Executive navy 5-tab ACB Board Portal (D1-D5) + PPTX/PDF export
            ├── entities/page.tsx      # ENT CRUD with visible RBI domain checkboxes
            ├── methodology/page.tsx   # MTH 3-col summary + SFB Industry Benchmark button
            ├── risk-assessment/page.tsx # ERA rules summary (strict H/M/L)
            ├── planning/page.tsx      # Live 3x3 A-I Matrix + Auto-Generate Plan + Q1-Q4 table
            ├── audits/page.tsx        # AUD selector, + Launch Audit, P1-S4 Inherent/Residual toggle, MAX-rule scorer
            ├── findings/page.tsx      # OBS/ACT list + PPTX/DOCX/PDF report downloads
            ├── universes/page.tsx     # CRCIC master universes (CAU/RSK/CTR/IND/CHK)
            ├── crosswalk/page.tsx     # STD clauses + mapped CTR chips
            ├── ingestion/page.tsx     # Real PDF/DOCX/TXT circular upload (SHA-256)
            └── admin/
                ├── users/page.tsx     # Domain Whitelist + Chinese Wall status + Tier 1 directory
                ├── access/page.tsx    # Re-exports UsersAdminPage
                ├── custom-fields/page.tsx # ENT/AUD/OBS JSONB schema list
                └── logs/page.tsx      # WORM audit trail + Event Forensics JSON diff panel
```

---

## 3. Non-Negotiable Security & Regulatory Invariants
- **Zero passwords anywhere**: No `password` or `password_hash` column in any model or migration.
- **Zero mock/demo data**: Database starts clean with only the 19 `id_sequences` prefixes and 9 RBI Para 22 parameter definitions (`0.00` weights).
- **Zero `"Critical"` severity tier**: Strictly `H`, `M`, `L` across all enums, UI badges, and math.
- **Pure `Decimal` / `NUMERIC` math**: Zero `float(` calls inside `/backend/app`.
- **WORM `audit_logs`**: Monthly `RANGE (timestamp_utc)` partitions, `PRIMARY KEY (id, timestamp_utc)`, `REVOKE UPDATE, DELETE, TRUNCATE FROM PUBLIC`, and `BEFORE UPDATE OR DELETE` trigger raising `WORM_VIOLATION`.
- **Email-bot-safe Magic Links**: `GET /api/v1/auth/magic/{token}` never consumes the token or issues a session; OTP verification via `POST /magic/{token}/verify-otp` is mandatory.
- **Functional Chinese Wall**: Protected routes require `is_audit_function = TRUE` (`ACB_Board_ReadOnly` is `GET`-only).
- **Real SMTP & Real LLM**: `email_service.py` uses `aiosmtplib`; `llm_client.py` calls `LLM_BASE_URL` and returns HTTP `503` when unconfigured/unreachable (never fake AI).

---

## 4. Key Bugs Already Fixed
1. `0001_clean_production_schema.py`: Split multi-statement `op.execute(...)` into individual calls for `asyncpg`.
2. `0002_rbia_modules_and_rbi_params.py`: Cast `:weight` as `CAST(:weight AS NUMERIC(5,2))` for `asyncpg`.
3. `governance.py`: Replaced `float()`/`round()` in D3 avg score and D5 MAP closure % with pure Python `Decimal`.
4. `docker-compose.yml`: Fixed `NEXT_PUBLIC_API_BASE_URL` → `NEXT_PUBLIC_API_URL: http://localhost:8000` and added `mailpit`.
5. `config.py` / `.env.example`: Defaulted `COOKIE_SECURE=false` for local HTTP so browsers keep `HttpOnly` cookies.
6. `frontend/node_modules`: Installed locally on host so IDE TypeScript checks (`npx tsc --noEmit`) pass with 0 errors.
7. `AppShell.tsx`: Added `authChecked` gate (stops 401 flash), persisted `financialYear` + sidebar collapse, interactive `⌘K` search dropdown, global `+ New` menu, auto-logout on TTL expiry, mobile drawer, and contextual horizontal sub-tabs for `Planning`, `Libraries`, and `Admin`.

---

## 5. Known Notes / Future Work
- `frontend/package.json` currently uses `next@14.2.15` (consider upgrading Next.js when convenient for upstream security patches).
- `next/font/google` occasionally fails transiently inside Docker builds; retrying `docker compose up --build -d frontend` resolves it immediately.
- Optional next feature: add bulk multi-select checkboxes on `/entities` and `/audits` (bulk `Audit_Manager` sign-off on `P1–P5` risks).
- Before real bank production deployment: set `COOKIE_SECURE=true`, replace `SECRET_KEY` and `POSTGRES_PASSWORD`, remove `mailpit`, point `SMTP_*` to the bank relay, and configure `LLM_BASE_URL`.
