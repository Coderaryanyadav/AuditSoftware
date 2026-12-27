# PRAMAAN — Project Structure

Updated on `2026-12-27` after repository cleanup (`v1.2.0`, Alembic head `0014_trgm_and_kra_policy`).

```text
.
├── .coderabbit.yaml              # CodeRabbit CLI review configuration
├── .env.example                  # Environment variable template (never commit .env)
├── .github/                      # CI workflow
├── .gitignore
├── AGENTS.md                     # Engineering invariants & quality gates
├── CHANGELOG.md
├── ISSUE_FIX_STATUS.md           # Complete 115-issue audit matrix (115/115 YES)
├── README.md                     # Docker & Native Local quick-start guide
├── docker-compose.yml            # All-in-one stack (postgres, migrator, backend, frontend)
├── run_docker_xyz.command        # One-click Docker launcher + XYZ Bank seed bundle
├── run_local_xyz.command         # One-click Native Local launcher (no Docker) + XYZ Bank seed
├── backend/
│   ├── Dockerfile                # Python 3.12 non-root runtime container
│   ├── alembic.ini
│   ├── alembic/                  # Migrations 0001–0014 (PostgreSQL 16 + WORM + pg_trgm)
│   ├── app/
│   │   ├── api/                  # FastAPI v1 routers & auth/RBAC deps
│   │   ├── cli.py                # Day-1 zero-demo-data HIA bootstrap CLI
│   │   ├── core/                 # Config, DB, Decimal engines, IDs, policy, security, reports
│   │   ├── main.py               # App entrypoint, /healthz & /readyz
│   │   └── models/               # SQLAlchemy 2.0 ORM models
│   ├── requirements.txt
│   ├── ruff.toml
│   ├── scripts/
│   │   └── seed_xyz_bank.py      # Standalone API-first XYZ Bank seeder & export verifier
│   └── tests/                    # Invariants, security hardening, and live integration tests
├── frontend/
│   ├── Dockerfile                # Next.js 15.5.12 standalone production image
│   ├── next.config.mjs           # CSP, security headers, standalone output
│   ├── package.json
│   ├── tailwind.config.ts
│   ├── tsconfig.json
│   └── src/
│       ├── app/                  # App Router pages (22 routes)
│       ├── components/           # AppShell, badges, shared UI components
│       ├── lib/                  # API client helpers
│       └── store/                # Zustand auth/context store
├── desktop/
│   ├── electron-builder.yml
│   ├── main.js
│   ├── package.json
│   └── preload.js                # Restricted IPC bridge (window.pramaanDesktop)
├── ops/
│   ├── archive_audit_logs.sh     # WORM partition archival helper
│   ├── backup_postgres.sh        # Encrypted PostgreSQL backup (age/gpg)
│   ├── init_db_roles.sql         # Dual-role setup (rbia_migrator vs. rbia_runtime)
│   ├── local_db.sh               # Native Homebrew PostgreSQL 16 manager
│   ├── restore_postgres.sh       # Encrypted PostgreSQL restore
│   ├── run_local.sh              # Native local backend/frontend runner
│   └── seed_xyz_bank.sh          # Docker wrapper for XYZ Bank seed & ./xyzbank_data/
├── scripts/
│   ├── export_source.py          # Optional single-file source bundle generator
│   └── live_clickthrough.cjs     # UI smoke check script
├── docs/                         # Architecture, API, security, design, and migration docs
└── xyzbank_data/                 # (gitignored) Local generated logins, fixtures & reports
```
