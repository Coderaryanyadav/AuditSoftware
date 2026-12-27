# PRAMAAN — Risk-Based Internal Audit (RBIA) Platform

**Version:** `1.1.0` (includes v2.1 Zero-Stall & KRA backend)  
**Regulatory Alignment:** RBI (Small Finance Banks – Internal Audit Function) Directions, 2026

PRAMAAN is an air-gapped, passwordless, zero-subjectivity RBIA platform built for Indian banks using **FastAPI + PostgreSQL 16 + Next.js 14 App Router + Electron**.

## Core Banking Invariants
- **Zero passwords** anywhere in the database schema (`Email-OTP` + scoped `MagicLink` auth only).
- **Zero `float`** in scoring, weightage, KRA, or 100-point audit rating math (`Decimal` / PostgreSQL `NUMERIC`).
- **Strictly `H / M / L`** ratings (no `"Critical"` tier).
- **Database-backed policy engine** (`bank_policy_config`) — `.env` acts as fallback only.
- **Immutable partitioned WORM `audit_logs`** (`RANGE (timestamp_utc)` monthly partitions, `WORM_VIOLATION` triggers, SHA-256 hash chain).
- **26 Universal 18-character ID prefixes** matching `^[A-Z]{3}-\d{4}-\d{9}$`.
- **UTC storage (`TIMESTAMPTZ`) / IST display (`Asia/Kolkata`)**.
- **Zero Google Fonts or external CDNs** (100% air-gapped safe).

## Quick Start (Docker Compose)
```bash
cp .env.example .env
# Replace SECRET_KEY, POSTGRES_PASSWORD, DATABASE_URL, SMTP_*, and FRONTEND_ORIGIN
docker compose up --build -d
docker compose exec -T backend alembic upgrade head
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
- [MIGRATION_GUIDE.md](docs/MIGRATION_GUIDE.md) — Alembic `0001`–`0008` chain & rollback notes
- [CHANGELOG.md](CHANGELOG.md) — Semantic version history
