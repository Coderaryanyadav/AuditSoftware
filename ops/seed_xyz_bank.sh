#!/usr/bin/env bash
set -euo pipefail

# Clean-slate XYZ Bank seeding & binary export verification wrapper for Docker Compose.
# Reads DB/API settings from environment / Compose without hardcoded secrets.

RESET_LOGS_FLAG=""
if [[ "${RESET_AUDIT_LOGS:-false}" == "true" ]]; then
  RESET_LOGS_FLAG="--reset-audit-logs"
fi

echo "==> Copying backend/scripts/seed_xyz_bank.py into sfb_rbia_backend:/tmp/seed_xyz_bank.py"
docker cp backend/scripts/seed_xyz_bank.py sfb_rbia_backend:/tmp/seed_xyz_bank.py

echo "==> Running clean-slate reset + XYZ Bank API seed + export verification"
docker compose exec -T -e PYTHONPATH=/app backend python /tmp/seed_xyz_bank.py \
  --api-url "${PRAMAAN_API_URL:-http://127.0.0.1:8000}" \
  --upload-dir "${UPLOAD_DIR:-/app/uploads}" \
  --export-dir "/tmp/pramaan_xyz_exports" \
  --reset \
  ${RESET_LOGS_FLAG} \
  --seed

echo "==> Done. Export artifacts verified inside sfb_rbia_backend:/tmp/pramaan_xyz_exports"
