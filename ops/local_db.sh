#!/usr/bin/env bash
set -euo pipefail

# Native local PostgreSQL 16 manager for PRAMAAN (zero Docker required).
# Usage: bash ops/local_db.sh {setup|start|stop|migrate|status}

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PG_FORMULA="postgresql@16"
PG_BIN="/opt/homebrew/opt/${PG_FORMULA}/bin"
export PATH="${PG_BIN}:${PATH}"

# Load .env safely without printing secrets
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
}

require_pg() {
  if ! command -v pg_isready >/dev/null 2>&1 || ! command -v psql >/dev/null 2>&1; then
    echo "[ERROR] ${PG_FORMULA} is not installed locally."
    echo "        Install it once with:  brew install ${PG_FORMULA}"
    exit 1
  fi
}

cmd="${1:-status}"
load_env

case "${cmd}" in
  start)
    require_pg
    brew services start "${PG_FORMULA}"
    echo "==> Waiting for PostgreSQL on ${DB_HOST}:${DB_PORT}..."
    for _ in $(seq 1 20); do
      if pg_isready -h "${DB_HOST}" -p "${DB_PORT}" >/dev/null 2>&1; then
        echo "[OK] PostgreSQL is ready."
        exit 0
      fi
      sleep 0.5
    done
    echo "[ERROR] PostgreSQL did not become ready in time."
    exit 1
    ;;

  stop)
    require_pg
    brew services stop "${PG_FORMULA}"
    echo "[OK] Stopped local ${PG_FORMULA}."
    ;;

  setup)
    require_pg
    if [[ -z "${DB_PASS}" ]]; then
      echo "[ERROR] POSTGRES_PASSWORD is missing in .env. Set it first."
      exit 1
    fi
    "$0" start
    psql -h "${DB_HOST}" -p "${DB_PORT}" -d postgres -v ON_ERROR_STOP=1 <<SQL
DO \$\$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '${DB_USER}') THEN
    CREATE ROLE ${DB_USER} WITH LOGIN PASSWORD '${DB_PASS}';
  END IF;
END \$\$;
SQL
    if ! psql -h "${DB_HOST}" -p "${DB_PORT}" -d postgres -tAc "SELECT 1 FROM pg_database WHERE datname='${DB_NAME}'" | grep -q 1; then
      createdb -h "${DB_HOST}" -p "${DB_PORT}" -O "${DB_USER}" "${DB_NAME}"
      echo "[OK] Created database '${DB_NAME}' owned by '${DB_USER}'."
    else
      echo "[SKIP] Database '${DB_NAME}' already exists."
    fi
    echo "[OK] Native PostgreSQL setup complete. Next: bash ops/local_db.sh migrate"
    ;;

  migrate)
    require_pg
    if [[ -z "${DB_PASS}" ]]; then
      echo "[ERROR] POSTGRES_PASSWORD is missing in .env."
      exit 1
    fi
    VENV_PY="${ROOT_DIR}/backend/.venv/bin/python"
    if [[ ! -x "${VENV_PY}" ]]; then
      echo "[ERROR] backend/.venv not found. Run: bash ops/run_local.sh backend-setup"
      exit 1
    fi
    export DATABASE_URL="postgresql+asyncpg://${DB_USER}:${DB_PASS}@${DB_HOST}:${DB_PORT}/${DB_NAME}"
    (cd "${ROOT_DIR}/backend" && "${VENV_PY}" -m alembic upgrade head)
    echo "[OK] Alembic migrations applied to local PostgreSQL."
    ;;

  status)
    if command -v pg_isready >/dev/null 2>&1; then
      pg_isready -h "${DB_HOST}" -p "${DB_PORT}" || true
    else
      echo "[INFO] ${PG_FORMULA} not installed yet (run: brew install ${PG_FORMULA})."
    fi
    ;;

  *)
    echo "Usage: bash ops/local_db.sh {setup|start|stop|migrate|status}"
    exit 1
    ;;
esac
