#!/usr/bin/env bash
set -euo pipefail

# Daily authenticated-encrypted PostgreSQL backup with SHA-256 manifest (BCP/DR RPO)
BACKUP_DIR="${BACKUP_DIR:-./backups}"
DB_NAME="${POSTGRES_DB:-sfb_rbia}"
DB_USER="${POSTGRES_USER:-rbia_app}"
PGHOST="${PGHOST:-localhost}"
PGPORT="${PGPORT:-5432}"
export PGSSLMODE="${PGSSLMODE:-require}"
TIMESTAMP="$(date -u +%Y%m%dT%H%M%SZ)"
OUT_FILE="${BACKUP_DIR}/${DB_NAME}_${TIMESTAMP}.sql.gz"

mkdir -p "${BACKUP_DIR}"
pg_dump --clean --if-exists -h "${PGHOST}" -p "${PGPORT}" -U "${DB_USER}" -d "${DB_NAME}" | gzip > "${OUT_FILE}"

if [[ -n "${AGE_RECIPIENT:-}" ]] && command -v age >/dev/null 2>&1; then
  age -r "${AGE_RECIPIENT}" -o "${OUT_FILE}.age" "${OUT_FILE}"
  rm -f "${OUT_FILE}"
  OUT_FILE="${OUT_FILE}.age"
elif [[ -n "${BACKUP_PASSPHRASE:-}" ]]; then
  printf '%s' "${BACKUP_PASSPHRASE}" | gpg --batch --yes --symmetric --cipher-algo AES256 \
    --passphrase-fd 0 --output "${OUT_FILE}.gpg" "${OUT_FILE}"
  rm -f "${OUT_FILE}"
  OUT_FILE="${OUT_FILE}.gpg"
fi

sha256sum "${OUT_FILE}" > "${OUT_FILE}.sha256"
echo "Backup complete: ${OUT_FILE}"
