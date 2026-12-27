#!/usr/bin/env bash
set -euo pipefail

# Daily encrypted PostgreSQL backup with SHA-256 integrity manifest (BCP/DR RPO)
BACKUP_DIR="${BACKUP_DIR:-./backups}"
DB_NAME="${POSTGRES_DB:-sfb_rbia}"
DB_USER="${POSTGRES_USER:-rbia_app}"
TIMESTAMP="$(date -u +%Y%m%dT%H%M%SZ)"
OUT_FILE="${BACKUP_DIR}/${DB_NAME}_${TIMESTAMP}.sql.gz"

mkdir -p "${BACKUP_DIR}"
pg_dump --clean --if-exists -U "${DB_USER}" -d "${DB_NAME}" | gzip > "${OUT_FILE}"

if [[ -n "${BACKUP_PASSPHRASE:-}" ]]; then
  openssl enc -aes-256-cbc -salt -pbkdf2 -pass env:BACKUP_PASSPHRASE \
    -in "${OUT_FILE}" -out "${OUT_FILE}.enc"
  rm -f "${OUT_FILE}"
  OUT_FILE="${OUT_FILE}.enc"
fi

sha256sum "${OUT_FILE}" > "${OUT_FILE}.sha256"
echo "Backup complete: ${OUT_FILE}"
