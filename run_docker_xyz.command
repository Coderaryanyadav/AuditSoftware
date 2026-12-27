#!/usr/bin/env bash
set -euo pipefail

# One-click Docker runner + XYZ Bank clean-slate seeder & export bundle (./xyzbank_data/).
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "${ROOT_DIR}"

echo "============================================================"
echo " PRAMAAN — DOCKER MODE (XYZ Bank)"
echo "============================================================"

if ! docker info >/dev/null 2>&1; then
  echo "[ERROR] Docker Desktop is not running. Start Docker Desktop or use ./run_local_xyz.command instead."
  exit 1
fi

echo "==> Starting PostgreSQL, Mailpit (dev SMTP), migrator, backend, and frontend containers..."
docker compose --profile dev -f docker-compose.yml -f docker-compose.dev-smtp.yml up --build -d

echo "==> Waiting for backend /readyz..."
for _ in $(seq 1 30); do
  if curl -fsS http://127.0.0.1:8000/readyz >/dev/null 2>&1; then
    break
  fi
  sleep 1
done
curl -fsS http://127.0.0.1:8000/readyz && echo ""

echo "==> Seeding XYZ Bank & generating ./xyzbank_data/..."
RESET_AUDIT_LOGS="${RESET_AUDIT_LOGS:-true}" bash "${ROOT_DIR}/ops/seed_xyz_bank.sh"

echo "============================================================"
echo " READY (Docker Mode)"
echo "  Frontend:      http://localhost:3000"
echo "  Backend API:   http://localhost:8000/readyz"
echo "  Mailpit Inbox: http://localhost:8025   (view all OTPs & Magic Links)"
echo "  XYZ Bank Data: ${ROOT_DIR}/xyzbank_data/"
echo "  Logins Guide:  ${ROOT_DIR}/xyzbank_data/XYZ_BANK_LOGINS_AND_GUIDE.md"
echo "============================================================"
