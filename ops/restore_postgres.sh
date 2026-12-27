#!/usr/bin/env bash
set -euo pipefail

# Verified PostgreSQL restore procedure (BCP/DR RTO drill)
if [[ $# -lt 1 ]]; then
  echo "Usage: $0 <backup_file.sql.gz[.age|.gpg]>" >&2
  exit 1
fi

BACKUP_FILE="$1"
DB_NAME="${POSTGRES_DB:-sfb_rbia}"
DB_USER="${POSTGRES_USER:-rbia_app}"
PGHOST="${PGHOST:-localhost}"
PGPORT="${PGPORT:-5432}"
export PGSSLMODE="${PGSSLMODE:-require}"

if [[ -f "${BACKUP_FILE}.sha256" ]]; then
  sha256sum -c "${BACKUP_FILE}.sha256"
fi

if [[ "${BACKUP_FILE}" == *.age ]]; then
  : "${AGE_IDENTITY:?Set AGE_IDENTITY path to decrypt .age backup}"
  age -d -i "${AGE_IDENTITY}" "${BACKUP_FILE}" \
    | gunzip | psql -v ON_ERROR_STOP=1 -h "${PGHOST}" -p "${PGPORT}" -U "${DB_USER}" -d "${DB_NAME}"
elif [[ "${BACKUP_FILE}" == *.gpg ]]; then
  : "${BACKUP_PASSPHRASE:?Set BACKUP_PASSPHRASE to decrypt .gpg backup}"
  printf '%s' "${BACKUP_PASSPHRASE}" | gpg --batch --yes --decrypt --passphrase-fd 0 "${BACKUP_FILE}" \
    | gunzip | psql -v ON_ERROR_STOP=1 -h "${PGHOST}" -p "${PGPORT}" -U "${DB_USER}" -d "${DB_NAME}"
else
  gunzip -c "${BACKUP_FILE}" | psql -v ON_ERROR_STOP=1 -h "${PGHOST}" -p "${PGPORT}" -U "${DB_USER}" -d "${DB_NAME}"
fi

echo "Restore completed into database: ${DB_NAME}"
