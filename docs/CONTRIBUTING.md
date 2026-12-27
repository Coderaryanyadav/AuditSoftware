# Contributing Guidelines — PRAMAAN

## Versioning Policy (Semantic Versioning)
PRAMAAN follows `MAJOR.MINOR.PATCH`:
- **MAJOR:** Breaking API, schema, or regulatory-architecture changes
- **MINOR:** Backward-compatible features (e.g., `1.1.0` adds v2.1 Zero-Stall & KRA APIs)
- **PATCH:** Bug fixes, security patches, and documentation updates

## Branch & Commit Conventions
- Create feature/fix branches off `main` (e.g., `fix/apply-fixes-patch`, `feat/v21-kra-ui`).
- Use Conventional Commits: `feat:`, `fix:`, `refactor:`, `docs:`, `test:`, `chore:`.
- Keep changes small, reviewable, and free of unrelated working artifacts.

## Non-Negotiable Banking Invariants
1. Zero `password` / `password_hash` columns anywhere.
2. Zero `float(` in scoring, weightage, KRA, or 100-point rating math (`Decimal` / `NUMERIC` only).
3. Strictly `H / M / L` ratings (no `"Critical"` tier).
4. Zero hardcoded demo data, bank-specific domains, Google Fonts, or external CDNs.
5. Every file upload must pass `app.core.upload_guard.validate_upload`.
6. Read bank policy thresholds dynamically from `bank_policy_config` (`.env` fallback only).
7. Store timestamps in UTC (`TIMESTAMPTZ`), render in IST (`Asia/Kolkata`).

## Mandatory Quality Gates Before Merging
```bash
python3 -m unittest backend/tests/test_production_invariants.py -v
ruff check backend/app
docker compose config -q
docker compose exec -T backend alembic upgrade head
cd frontend && npx tsc --noEmit && npm run build
```
