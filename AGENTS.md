# PRAMAAN — Agent Instructions (GSD + Ralph Loop + CodeRabbit)

## Stack
- **Backend:** `/backend` — Python 3.12, FastAPI, SQLAlchemy 2.0 (async), Alembic, PostgreSQL 16 (`sfb_rbia_backend`, `sfb_rbia_postgres`).
- **Frontend:** `/frontend` — Next.js 14 App Router, React 18, TypeScript, Tailwind CSS, Zustand (`sfb_rbia_frontend`).
- **Desktop:** `/desktop` — Electron + `electron-builder` macOS `.dmg` wrapper.
- **Ops:** `/ops/` — Encrypted backup, restore, and WORM partition archival scripts.

## Installed Engineering Workflows
1. **GSD Core (`@opengsd/gsd-core` v1.26.0):** Installed in `./.agents/` for Antigravity (spec-driven phases, fresh-context subagents, hooks).
2. **CodeRabbit CLI (`coderabbit`):** Configured via `.coderabbit.yaml`. Run `coderabbit review --uncommitted` after signing in (`coderabbit auth login`).
3. **Ralph Loop (`snarktank/ralph`):** Installed in `scripts/ralph/` (`ralph.sh`, `prd.json`, `progress.txt`, `prompt.md`, `CLAUDE.md`).

## Quality Gates (Must Pass Every Iteration)
```bash
# 1. Backend production invariants (run from repo root)
python3 -m unittest backend/tests/test_production_invariants.py -v

# 2. Backend security & live API integration tests (run inside Docker container)
docker compose exec -T backend python -m pytest -v tests/test_live_api_integration.py tests/test_security_hardening.py

# 3. Lint, dependency audit, compose & migration check
ruff check backend/app
pip-audit -r backend/requirements.txt
docker compose config -q
docker compose exec -T backend alembic upgrade head

# 4. Frontend strict TypeScript & production build
cd frontend && npx tsc --noEmit && npm run build

# 5. CodeRabbit local review (when signed in)
coderabbit review --uncommitted --config .coderabbit.yaml
```

## Non-Negotiable Banking Invariants
- Zero `password` / `password_hash` columns anywhere.
- Zero `float(` in scoring, weightage, or 100-point rating math (use `Decimal` / `NUMERIC`).
- Strictly `H / M / L` ratings (no `"Critical"` tier).
- Zero hardcoded demo data, zero Google Fonts / external CDNs.
- Every file upload must pass `app.core.upload_guard.validate_upload`.
- Read bank policy thresholds/cutoffs/rating rules dynamically from `bank_policy_config` (never hardcode policy numbers).
- All timestamps stored in UTC (`TIMESTAMPTZ`) and rendered in IST (`Asia/Kolkata`).
