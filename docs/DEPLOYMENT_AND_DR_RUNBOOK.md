# Sentinel RBIA — Deployment & BCP/DR Runbook

## 1. Air-Gapped / On-Premises Deployment
1. Configure production `.env` (strong `SECRET_KEY` >= 32 chars, `COOKIE_SECURE=true`, PostgreSQL `sslmode=require`, bank SMTP relay, optional private `LLM_BASE_URL`, `AV_SCAN_ENABLED=true`).
2. Start the stack:
   ```bash
   docker compose up --build -d
   ```
3. Verify liveness & readiness:
   - `GET /healthz` → HTTP `200`
   - `GET /readyz` → HTTP `200` (live DB + Alembic head + disk space)
4. Bootstrap the first `HIA_CAE`:
   ```bash
   docker compose exec backend python -m app.cli bootstrap-hia --email hia@yourbank.com --domain yourbank.com
   ```

## 2. TLS & Reverse Proxy
Terminate TLS 1.2/1.3 at the bank's reverse proxy (Nginx / F5 / Kong) forwarding `X-Forwarded-Proto: https` and `X-Request-ID`.

## 3. CERT-In NTP Time Synchronization
Configure host OS `chrony` / `systemd-timesyncd` to sync strictly with NIC (`time.nic.in`) or NPL (`time.nplindia.org`). All database timestamps are stored in UTC and displayed in IST (`Asia/Kolkata`).

## 4. Backup, Restore & WORM Archival (`/ops/`)
- Daily encrypted backup: `./ops/backup_postgres.sh` (set `BACKUP_PASSPHRASE` for AES-256-CBC + SHA-256 manifest)
- Verified DR restore drill: `./ops/restore_postgres.sh <backup_file>`
- 10-year WORM partition archival: `./ops/archive_audit_logs.sh audit_logs_YYYY_MM`

## 5. Clean-Exit Data Export
An authenticated `HIA_CAE` can download the complete bank database (all tables as JSON + manifest) via `POST /api/v1/admin/full-bank-export`.
