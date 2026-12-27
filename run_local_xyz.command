#!/usr/bin/env bash
set -euo pipefail

# One-click NATIVE LOCAL runner (NO Docker needed) + XYZ Bank seed & export bundle (./xyzbank_data/).
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "${ROOT_DIR}"

echo "============================================================"
echo " PRAMAAN — NATIVE LOCAL MODE (No Docker, XYZ Bank)"
echo "============================================================"

# Load .env
if [[ -f "${ROOT_DIR}/.env" ]]; then
  set -a
  # shellcheck disable=SC1090
  source "${ROOT_DIR}/.env"
  set +a
fi

DB_NAME="${POSTGRES_DB:-sfb_rbia}"
DB_USER="${POSTGRES_USER:-rbia_app}"
DB_PASS="${POSTGRES_PASSWORD:-}"
DB_PORT="${POSTGRES_PORT:-5432}"

if [[ -z "${DB_PASS}" ]]; then
  echo "[ERROR] POSTGRES_PASSWORD is missing in .env."
  exit 1
fi

export DATABASE_URL="postgresql+asyncpg://${DB_USER}:${DB_PASS}@127.0.0.1:${DB_PORT}/${DB_NAME}"
export UPLOAD_DIR="${LOCAL_UPLOAD_DIR:-${ROOT_DIR}/backend/local_uploads}"
export NEXT_PUBLIC_API_URL="${NEXT_PUBLIC_API_URL:-http://127.0.0.1:8000}"
# Local dev fake SMTP catcher (prints OTPs & Magic Links right in this terminal)
export SMTP_HOST="127.0.0.1"
export SMTP_PORT="1025"
export SMTP_USER=""
export SMTP_PASS=""
export SMTP_USE_TLS="false"
export SMTP_STARTTLS="false"
export SMTP_FROM="noreply@xyzbank.in"
mkdir -p "${UPLOAD_DIR}"

# 1. Local PostgreSQL 16
bash "${ROOT_DIR}/ops/local_db.sh" setup

# 2. Backend virtualenv + migrations
VENV_PY="${ROOT_DIR}/backend/.venv/bin/python"
if [[ ! -x "${VENV_PY}" ]]; then
  bash "${ROOT_DIR}/ops/run_local.sh" backend-setup
fi
bash "${ROOT_DIR}/ops/local_db.sh" migrate

# 3. Start Backend & Frontend natively
if [[ ! -d "${ROOT_DIR}/frontend/node_modules" ]]; then
  (cd "${ROOT_DIR}/frontend" && npm ci)
fi

cleanup() {
  echo ""
  echo "==> Stopping local fake SMTP, backend & frontend..."
  kill "${SMTP_PID:-}" "${BACKEND_PID:-}" "${FRONTEND_PID:-}" 2>/dev/null || true
}
trap cleanup EXIT INT TERM

echo "==> Starting local dev fake SMTP catcher on 127.0.0.1:1025..."
"${VENV_PY}" "${ROOT_DIR}/ops/dev_smtp_catcher.py" &
SMTP_PID=$!

echo "==> Starting FastAPI backend natively on http://127.0.0.1:8000..."
(cd "${ROOT_DIR}/backend" && exec "${ROOT_DIR}/backend/.venv/bin/uvicorn" app.main:app --host 127.0.0.1 --port 8000 --reload) &
BACKEND_PID=$!

echo "==> Starting Next.js frontend natively on http://127.0.0.1:3000..."
(cd "${ROOT_DIR}/frontend" && exec npm run dev) &
FRONTEND_PID=$!

echo "==> Waiting for native backend /readyz..."
for _ in $(seq 1 30); do
  if curl -fsS http://127.0.0.1:8000/readyz >/dev/null 2>&1; then
    break
  fi
  sleep 1
done

# 4. Seed XYZ Bank & export complete ./xyzbank_data/ folder
RESET_FLAGS="--reset"
if [[ "${RESET_AUDIT_LOGS:-true}" == "true" ]]; then
  RESET_FLAGS="--reset --reset-audit-logs"
fi
echo "==> Seeding XYZ Bank into local PostgreSQL & building ./xyzbank_data/..."
PYTHONPATH="${ROOT_DIR}/backend" "${VENV_PY}" "${ROOT_DIR}/backend/scripts/seed_xyz_bank.py" \
  --api-url "http://127.0.0.1:8000" \
  --upload-dir "${UPLOAD_DIR}" \
  --export-dir "${ROOT_DIR}/xyzbank_data" \
  ${RESET_FLAGS} \
  --seed

echo "============================================================"
echo " READY (Native Local Mode — Zero Docker)"
echo "  Frontend:      http://localhost:3000"
echo "  Backend API:   http://localhost:8000/readyz"
echo "  Dev SMTP Log:  Printed live in this terminal (127.0.0.1:1025)"
echo "  XYZ Bank Data: ${ROOT_DIR}/xyzbank_data/"
echo "  Logins Guide:  ${ROOT_DIR}/xyzbank_data/XYZ_BANK_LOGINS_AND_GUIDE.md"
echo "  Press Ctrl+C to stop Backend & Frontend."
echo "============================================================"
wait
