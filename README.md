# PRAMAAN — Risk-Based Internal Audit (RBIA) Platform

**Version:** `1.2.0` (115/115 audit issues resolved, v2.1 Zero-Stall & KRA complete)  
**Regulatory Alignment:** RBI (Small Finance Banks – Internal Audit Function) Directions, 2026

PRAMAAN is an air-gapped, passwordless, zero-subjectivity RBIA platform built for Indian banks using **FastAPI + PostgreSQL 16 + Next.js 15.5.12 App Router (standalone) + Electron**.

## Core Banking Invariants
- **Zero passwords** anywhere in the database schema (`Email-OTP` + scoped `MagicLink` auth only).
- **Zero `float`** in scoring, weightage, KRA, or 100-point audit rating math (`Decimal` / PostgreSQL `NUMERIC`).
- **Strictly `H / M / L`** ratings (no `"Critical"` tier).
- **Database-backed policy engine** (`bank_policy_config`) — `.env` acts as fallback only.
- **Immutable partitioned WORM `audit_logs`** (`RANGE (timestamp_utc)` monthly partitions, `WORM_VIOLATION` triggers, SHA-256 hash chain).
- **31 Universal 18-character ID prefixes** matching `^[A-Z]{3}-\d{4}-\d{9}$`.
- **UTC storage (`TIMESTAMPTZ`) / IST display (`Asia/Kolkata`)**.
- **Zero Google Fonts or external CDNs** (100% air-gapped safe).

### Quick Start — Mode 1: Docker Compose (All-in-One)
```bash
cp .env.example .env
# Replace SECRET_KEY, POSTGRES_PASSWORD, DATABASE_URL, SMTP_*, and FRONTEND_ORIGIN
docker compose up --build -d
```
*(Migrations run automatically via the dedicated one-shot `migrator` Compose service up to Alembic head `0023_v10_pg_single_source`.)*

### Quick Start — Mode 2: Native Local (No Docker Required)
One-time setup (macOS Homebrew):
```bash
brew install postgresql@16 python@3.12
bash ops/local_db.sh setup
bash ops/run_local.sh backend-setup
bash ops/local_db.sh migrate
```
Run anytime without Docker Desktop:
```bash
bash ops/run_local.sh all          # Starts local Postgres + migrates + Backend + Frontend
# Or individually in separate terminals:
bash ops/local_db.sh start
bash ops/run_local.sh backend
bash ops/run_local.sh frontend
```
*(Note: Stop one mode before starting the other so ports `5432`, `8000`, and `3000` do not collide.)*

### Optional: Clean-Slate XYZ Bank Test Seed & Report Bundle
```bash
# Resets app tables, seeds XYZ Bank (xyzbank.in), verifies all DOCX/PPTX/PDF/CSV/ZIP exports,
# and writes the logins guide + fixtures + reports into ./xyzbank_data/
RESET_AUDIT_LOGS=true bash ops/seed_xyz_bank.sh
```

### Day-1 Clean Bootstrap (Zero Seeded Demo Data)
```bash
docker compose exec backend python -m app.cli bootstrap-hia \
  --email hia@yourbank.com \
  --domain yourbank.com \
  --name "Head of Internal Audit"
```

### Verify Health
- Backend readiness: `http://localhost:8000/readyz`
- Frontend: `http://localhost:3000`

## Quality Gates
```bash
python3 -m unittest backend/tests/test_production_invariants.py -v
ruff check backend/app
docker compose config -q
cd frontend && npx tsc --noEmit && npm run build
```

## Documentation Suite
- [ARCHITECTURE.md](docs/ARCHITECTURE.md) — System architecture & dependency map
- [PROJECT_STRUCTURE.md](docs/PROJECT_STRUCTURE.md) — Repository layout & module boundaries
- [NAMING_CONVENTIONS.md](docs/NAMING_CONVENTIONS.md) — Cross-stack naming standards
- [API_DOCUMENTATION.md](docs/API_DOCUMENTATION.md) — FastAPI v1 router catalog
- [DEPENDENCIES.md](docs/DEPENDENCIES.md) — Runtime & tooling dependencies
- [CONTRIBUTING.md](docs/CONTRIBUTING.md) — Branching, commit, and quality-gate rules
- [MIGRATION_GUIDE.md](docs/MIGRATION_GUIDE.md) — Alembic `0001`–`0023` chain (`0023_v10_pg_single_source`) & rollback notes
- [ISSUE_FIX_STATUS.md](ISSUE_FIX_STATUS.md) — Complete 115-issue audit matrix (`115/115 YES`)
- [CHANGELOG.md](CHANGELOG.md) — Semantic version history

## Enterprise AI & Intelligence Modules (Latest)
- **AI Assistant (`/ai-assistant`):** Live PostgreSQL analytics (`pramaan-live-db-analyst`), Hybrid RAG (`tsvector` GIN + TF-IDF + RRF + LM Studio embedding rerank), persistent chat threads & SSE streaming, rolling context compression, feedback ratings, citation slide-over drawer, and Green/Red local LLM auto-connect pill.
- **Upload Circulars → Auto Library Suggestions (`/ingestion`):** Multi-line clause grouping (up to 60 clauses), Chapter V Domain `[A]`–`[Z]` auto-tagging, duplicate similarity scoring vs. existing controls, bulk review actions, and Maker-Checker commit into `STD → CAU → RSK → CTR (cause_id FK) → IND → CHK`.
- **Enterprise Intelligence Hub (`/intelligence`):** AES-256-GCM + AAD encrypted evidence vault (`evidence_vault.py`, wired into `execution.py`, `planning.py`, and `universes.py`), pure-Python RBIA relationship & impact graph with interactive SVG diagram (`rbia_graph.py`), pure-`Decimal` Audit Closure Readiness Scorecard (`readiness_engine.py`, also shown live beside **Finalize Audit** in `/audits`), Regulatory Crosswalk Deltas, and A4 Evidence Integrity Certificate PDFs.
- **Board Exports (`/governance`):** Widescreen 16:9 PPTX decks (with native bar charts) and styled Landscape A4 Platypus PDFs.
- **Automation & CI:** Dedicated background worker (`python -m app.worker`), live Header SLA Notification Bell (`/api/v1/enterprise/alerts`), GitHub Actions CI (`.github/workflows/ci.yml`), and Playwright E2E smoke suite (`frontend/e2e/smoke.spec.ts`).
