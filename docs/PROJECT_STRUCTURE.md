# Project Structure — PRAMAAN

```text
.
├── backend/
│   ├── Dockerfile                 # Pinned python:3.12.10-slim, read-only app source
│   ├── alembic.ini
│   ├── alembic/
│   │   ├── env.py                 # Escapes '%' in DATABASE_URL
│   │   └── versions/              # 0001 through 0008_v21_zero_stall_and_kra
│   ├── app/
│   │   ├── main.py                # FastAPI entrypoint & router registration
│   │   ├── cli.py                 # bootstrap-hia CLI
│   │   ├── api/
│   │   │   ├── deps.py            # Principal & RBAC dependencies
│   │   │   └── v1/                # 13 REST API routers
│   │   ├── core/                  # Engines, security, policy, IDs, adapters
│   │   └── models/                # foundation.py, rbia.py, modules.py, v21.py
│   ├── requirements.txt
│   ├── ruff.toml                  # Rules: E, F, I, B, S
│   └── tests/                     # Invariants, security, live API integration, smoke
├── frontend/
│   ├── Dockerfile                 # Direct `next start` PID 1, heap cap
│   ├── next.config.mjs            # Dynamic CSP, poweredByHeader: false, unoptimized images
│   ├── package.json
│   └── src/
│       ├── app/                   # Next.js 14 App Router (22 routes)
│       ├── components/            # AppShell, IdBadge, ui/{EmptyState,PageHeader,RatingBadge,Skeleton}
│       ├── lib/api.ts             # Credentialed fetch wrapper
│       └── store/authStore.ts     # Zustand auth state
├── desktop/                       # Electron + electron-builder macOS .dmg wrapper
├── ops/                           # backup_postgres.sh, restore_postgres.sh, archive_audit_logs.sh
├── docs/                          # Standardized architecture & operations documentation
├── scripts/                       # Utility scripts (live_clickthrough.cjs, ralph/)
├── docker-compose.yml             # Isolated db_net, healthchecks, read-only hardening
├── .env.example                   # Documented environment variable template
├── .coderabbit.yaml               # Automated review rules (v2 schema)
├── AGENTS.md                      # Agent quality gates & banking invariants
├── CHANGELOG.md                   # Semantic version history
└── README.md                      # Entrypoint documentation
```

## Non-Runtime / Working Artifacts (Do Not Ship in Production Images)
- `ScreenShots/` — UI reference screenshots
- `codebase_export/` — Local bundled snapshots (generated via `bundle_codebase.py`)
- `Context/`, `chat.md`, `fixes.md`, `fixes.patch`, `Features.md` — Working notes & reference specs (excluded from backend Docker image and CodeRabbit review scope)
- `backend/scripts/` — Currently empty directory retained for future operational scripts
