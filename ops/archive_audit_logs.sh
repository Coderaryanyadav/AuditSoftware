#!/usr/bin/env bash
set -euo pipefail

# Export old monthly audit_logs partition to WORM-ready cold storage (10-year RBI retention)
if [[ $# -lt 1 ]]; then
  echo "Usage: $0 <partition_table_name e.g. audit_logs_2026_01>" >&2
  exit 1
fi

PART="$1"
ARCHIVE_DIR="${ARCHIVE_DIR:-./worm_archive}"
DB_NAME="${POSTGRES_DB:-sfb_rbia}"
DB_USER="${POSTGRES_USER:-rbia_app}"
OUT_FILE="${ARCHIVE_DIR}/${PART}.csv.gz"

mkdir -p "${ARCHIVE_DIR}"
psql -U "${DB_USER}" -d "${DB_NAME}" -c "\COPY ${PART} TO STDOUT WITH CSV HEADER" | gzip > "${OUT_FILE}"
sha256sum "${OUT_FILE}" > "${OUT_FILE}.sha256"
echo "Archived WORM partition: ${OUT_FILE}"
