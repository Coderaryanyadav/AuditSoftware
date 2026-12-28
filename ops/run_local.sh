#!/usr/bin/env bash
set -euo pipefail

# Native local runner for PRAMAAN (Backend + Frontend without Docker Desktop).
# Usage: bash ops/run_local.sh {backend-setup|backend|frontend|all}

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BACKEND_DIR="${ROOT_DIR}/backend"
FRONTEND_DIR="${ROOT_DIR}/frontend"
VENV_DIR="${BACKEND_DIR}/.venv"

load_env() {
  if [[ -f "${ROOT_DIR}/.env" ]]; then
    set -a
    # shellcheck disable=SC1090
    source "${ROOT_DIR}/.env"
    set +a
  fi
  DB_NAME="${POSTGRES_DB:-sfb_rbia}"
  DB_USER="${POSTGRES_USER:-rbia_app}"
  DB_PASS="${POSTGRES_PASSWORD:-}"
  DB_HOST="127.0.0.1"
  DB_PORT="${POSTGRES_PORT:-5432}"
  if [[ -n "${DB_PASS}" ]]; then
    export DATABASE_URL="postgresql+asyncpg://${DB_USER}:${DB_PASS}@${DB_HOST}:${DB_PORT}/${DB_NAME}"
  fi
  export UPLOAD_DIR="${LOCAL_UPLOAD_DIR:-${ROOT_DIR}/backend/local_uploads}"
  if [[ "${SMTP_HOST:-}" == "mailpit" ]]; then
    export SMTP_HOST="127.0.0.1"
    export SMTP_PORT="${SMTP_PORT:-1025}"
    export SMTP_USE_TLS="false"
    export SMTP_STARTTLS="false"
  fi
  mkdir -p "${UPLOAD_DIR}"
}

pick_python() {
  if command -v python3.12 >/dev/null 2>&1; then
    echo "python3.12"
  else
    echo "python3"
  fi
}

setup_backend() {
  local py
  py="$(pick_python)"
  if [[ "${py}" == "python3" ]]; then
    echo "[WARN] python3.12 not found; using $(python3 --version). Recommend: brew install python@3.12"
  fi
  if [[ ! -d "${VENV_DIR}" ]]; then
    echo "==> Creating virtualenv at backend/.venv with ${py}"
    "${py}" -m venv "${VENV_DIR}"
  fi
  "${VENV_DIR}/bin/pip" install --upgrade pip
  "${VENV_DIR}/bin/pip" install -r "${BACKEND_DIR}/requirements.txt"
  echo "[OK] Backend virtualenv ready."
}

run_backend() {
  load_env
  if [[ ! -x "${VENV_DIR}/bin/uvicorn" ]]; then
    setup_backend
  fi
  echo "==> Starting FastAPI backend natively on http://127.0.0.1:8000 (UPLOAD_DIR=${UPLOAD_DIR})"
  cd "${BACKEND_DIR}" && exec "${VENV_DIR}/bin/uvicorn" app.main:app --host 127.0.0.1 --port 8000 --reload
}

run_frontend() {
  export NEXT_PUBLIC_API_URL="${NEXT_PUBLIC_API_URL:-http://localhost:8000}"
  echo "==> Starting Next.js frontend natively on http://localhost:3000 (API=${NEXT_PUBLIC_API_URL})"
  if [[ ! -d "${FRONTEND_DIR}/node_modules" ]]; then
    (cd "${FRONTEND_DIR}" && npm ci)
  fi
  cd "${FRONTEND_DIR}" && exec npm run dev
}

cmd="${1:-all}"
case "${cmd}" in
  backend-setup)
    setup_backend
    ;;
  backend)
    run_backend
    ;;
  frontend)
    run_frontend
    ;;
  all)
    load_env
    bash "${ROOT_DIR}/ops/local_db.sh" start
    if [[ ! -x "${VENV_DIR}/bin/uvicorn" ]]; then
      setup_backend
    fi
    bash "${ROOT_DIR}/ops/local_db.sh" migrate
    echo "==> Starting Backend + Frontend natively (Ctrl+C to stop both)..."
    trap 'kill 0 2>/dev/null || true' EXIT INT TERM
    run_backend &
    run_frontend &
    wait
    ;;
  *)
    echo "Usage: bash ops/run_local.sh {backend-setup|backend|frontend|all}"
    exit 1
    ;;
esac
