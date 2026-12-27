# Dependencies Overview — PRAMAAN

## Backend (`backend/requirements.txt`)
- **Framework:** FastAPI, Uvicorn, Pydantic v2, pydantic-settings
- **Database:** SQLAlchemy 2.0 (async), asyncpg, Alembic, PostgreSQL 16
- **Security & Email:** aiosmtplib, python-multipart
- **Reporting & Exports:** ReportLab / python-docx / python-pptx (as configured in `requirements.txt`)
- **Linting & Quality:** Ruff (`backend/ruff.toml` with `select = ["E", "F", "I", "B", "S"]`)

## Frontend (`frontend/package.json` — `v1.0.0`)
- **Framework:** Next.js `15.5.12` (App Router), React `18.3.1`, TypeScript (strict)
- **Styling:** Tailwind CSS (zero external CDNs / Google Fonts)
- **State:** Zustand (`src/store/authStore.ts`)
- **Grid Layout:** `react-grid-layout` (installed; drag-and-drop wiring on `/governance` queued as follow-up)

> **Security Note:** Next.js has been upgraded from `14.2.15` to `15.5.12` with React `18.3.1` compatibility verified cleanly.

## Desktop (`desktop/package.json` — `v1.0.0`)
- **Runtime:** Electron + `electron-builder` (macOS `arm64` `.dmg` wrapper)

## Infrastructure
- **Containers:** `postgres:16-alpine` (with `--data-checksums`), `python:3.12.10-slim` (read-only app source), `node:20-alpine` (`next start` PID 1)
- **Dev Profile Only:** `axllent/mailpit` (gated behind `profiles: ["dev"]`)
