#!/usr/bin/env bash
set -euo pipefail

# Verified PostgreSQL restore procedure (BCP/DR RTO drill)
if [[ $# -lt 1 ]]; then
  echo "Usage: $0 <backup_file.sql.gz[.enc]>" >&2
  exit 1
fi

BACKUP_FILE="$1"
DB_NAME="${POSTGRES_DB:-sfb_rbia}"
DB_USER="${POSTGRES_USER:-rbia_app}"

if [[ -f "${BACKUP_FILE}.sha256" ]]; then
  sha256sum -c "${BACKUP_FILE}.sha256"
fi

if [[ "${BACKUP_FILE}" == *.enc ]]; then
  : "${BACKUP_PASSPHRASE:?Set BACKUP_PASSPHRASE to decrypt backup}"
  openssl enc -d -aes-256-cbc -pbkdf2 -pass env:BACKUP_PASSPHRASE -in "${BACKUP_FILE}" \
    | gunzip | psql -v ON_ERROR_STOP=1 -U "${DB_USER}" -d "${DB_NAME}"
else
  gunzip -c "${BACKUP_FILE}" | psql -v ON_ERROR_STOP=1 -U "${DB_USER}" -d "${DB_NAME}"
fi

echo "Restore completed into database: ${DB_NAME}"
