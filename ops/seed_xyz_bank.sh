#!/usr/bin/env bash
set -euo pipefail

# Clean-slate XYZ Bank seeding & binary export verification wrapper for Docker Compose.
# Reads DB/API settings from environment / Compose without hardcoded secrets.
# Copies all generated test fixtures, reports, and login guide into ./xyzbank_data/

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LOCAL_OUT_DIR="${ROOT_DIR}/xyzbank_data"

RESET_LOGS_FLAG=""
if [[ "${RESET_AUDIT_LOGS:-false}" == "true" ]]; then
  RESET_LOGS_FLAG="--reset-audit-logs"
fi

echo "==> Copying backend/scripts/seed_xyz_bank.py into sfb_rbia_backend:/tmp/seed_xyz_bank.py"
docker cp "${ROOT_DIR}/backend/scripts/seed_xyz_bank.py" sfb_rbia_backend:/tmp/seed_xyz_bank.py

echo "==> Running clean-slate reset + XYZ Bank API seed + export verification"
docker compose -f "${ROOT_DIR}/docker-compose.yml" exec -T -e PYTHONPATH=/app backend python /tmp/seed_xyz_bank.py \
  --api-url "${PRAMAAN_API_URL:-http://127.0.0.1:8000}" \
  --upload-dir "${UPLOAD_DIR:-/app/uploads}" \
  --export-dir "/tmp/pramaan_xyz_exports" \
  --reset \
  ${RESET_LOGS_FLAG} \
  --seed

echo "==> Copying complete XYZ Bank bundle to ${LOCAL_OUT_DIR}"
rm -rf "${LOCAL_OUT_DIR}"
mkdir -p "${LOCAL_OUT_DIR}"
docker cp sfb_rbia_backend:/tmp/pramaan_xyz_exports/. "${LOCAL_OUT_DIR}/"

echo "==> Done. All XYZ Bank logins, fixtures & exported reports are in: ${LOCAL_OUT_DIR}"
ls -lh "${LOCAL_OUT_DIR}"
