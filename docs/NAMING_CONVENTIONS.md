# Naming Conventions — PRAMAAN

Conventions follow each language's idiomatic standard while maintaining predictability across the stack.

| Layer / Artifact | Convention | Example |
|---|---|---|
| Python modules & files | `snake_case.py` | `remediation_engine.py`, `v21_workflows.py` |
| Python functions & variables | `snake_case` | `generate_display_id()`, `sla_due_utc` |
| Python classes & Pydantic models | `PascalCase` | `KickoffNomination`, `KraComputeIn` |
| Python constants | `UPPER_SNAKE_CASE` | `ALLOWED_PREFIXES`, `EXPECTED_ALEMBIC_HEAD` |
| SQL tables & columns | `snake_case` (plural tables) | `kickoff_nominations`, `final_score` |
| SQL constraints & indexes | `ck_<table>_<rule>`, `ix_<table>_<cols>` | `ck_kra_score_range`, `ix_blk_status` |
| Alembic revisions | `NNNN_descriptive_slug.py` | `0008_v21_zero_stall_and_kra.py` |
| TypeScript / React components | `PascalCase.tsx` | `AppShell.tsx`, `RatingBadge.tsx` |
| TypeScript variables & functions | `camelCase` | `fetchGovernanceMetrics()` |
| Next.js App Router pages | `kebab-case/page.tsx` | `src/app/risk-assessment/page.tsx` |
| API endpoints | `/api/v1/<kebab-case-resource>` | `/api/v1/v21/zero-stall/run` |
| CSS classes | `kebab-case` / Tailwind utilities | `badge-high`, `print-table` |
| Environment variables | `UPPER_SNAKE_CASE` | `DATABASE_URL`, `SECRET_KEY` |
| Documentation files | `UPPER_SNAKE_CASE.md` (existing repo standard) | `ARCHITECTURE.md`, `API_DOCUMENTATION.md` |
| Shell scripts (`ops/`) | `snake_case.sh` | `backup_postgres.sh`, `archive_audit_logs.sh` |
| Test files | `test_<module>.py` | `test_production_invariants.py` |

## Prohibited File Names
Never commit files named `final`, `final2`, `latest`, `temp`, `copy`, `old-version`, or `test2`. Use Git branches and Semantic Version tags instead.
