# SENTINEL RBIA — Security & Regulatory Compliance Matrix

Prepared for **CISO Sign-Off** and **CERT-In Empanelled VAPT (Safe-to-Host)** review.

| Control Domain | Implemented Technical Control | Codebase Location | Regulatory Mapping |
| :--- | :--- | :--- | :--- |
| **Zero-Password Auth** | No `password` / `password_hash` column; Email + 6-digit OTP (`HttpOnly`, `SameSite=Strict`, 30m idle timeout) | `models/foundation.py`, `core/security.py`, `api/v1/auth.py` | RBI IAF 2026; OWASP ASVS V2 |
| **Bot-Safe Magic Links** | `GET /magic/{token}` neutral landing; session issued only after OTP verification (max 3 attempts) | `api/v1/auth.py`, `app/magic/[token]/page.tsx` | RBI Cyber 2026; OWASP A07 |
| **Functional Chinese Wall** | `is_audit_function = TRUE` guard on audit routes; `ACB_Board_ReadOnly` restricted to `GET` | `api/deps.py` | RBI IAF 2026 Para 51J; OWASP A01 |
| **WORM Audit Trail** | Monthly `RANGE (timestamp_utc)` partitions, `PRIMARY KEY (id, timestamp_utc)`, `REVOKE UPDATE/DELETE/TRUNCATE`, `WORM_VIOLATION` trigger | `alembic/versions/0001_clean_production_schema.py`, `api/v1/automation.py` | CERT-In 2022 (180-day+ / 10-yr archival); RBI IAF 2026 |
| **Security Headers & CSRF** | `HSTS`, `CSP`, `nosniff`, `DENY`, `no-referrer`, `Permissions-Policy`, strict `Origin` check on mutating methods, generic HTTP 500 error IDs | `core/security_headers.py`, `main.py` | OWASP Top 10 (A05/A01); CERT-In |
| **Secure File Upload** | Extension allowlist, magic-byte MIME check, 25 MB cap, path traversal & double-extension rejection, UUID naming, server-side `SHA-256`, `AV_SCAN_ENABLED` hook | `core/upload_guard.py` | OWASP A03/A04; RBI Cyber 2026 |
| **AI / SSRF Guardrail** | Private `LLM_BASE_URL` only (HTTP `503` if unset), metadata IP block (`169.254.169.254`), zero fake AI responses | `core/llm_client.py`, `core/upload_guard.py` | DPDP Act 2023; RBI IT Outsourcing 2023 |
| **Container Hardening** | Non-root `USER appuser` in `backend/Dockerfile`, PostgreSQL 16 healthcheck, isolated Compose network | `backend/Dockerfile`, `docker-compose.yml` | CERT-In; CIS Docker Benchmark |
| **SIEM & Time Integrity** | Structured JSON logs for auth/403/409/422/500 events; UTC storage (`TIMESTAMPTZ`) & IST (`Asia/Kolkata`) display | `core/security_headers.py`, `core/time_utils.py` | CERT-In 2022 (NIC/NPL NTP sync) |

## Pre-Go-Live Bank Checklist (Infrastructure / Ops)
- [ ] Complete **CERT-In empanelled VAPT (Safe-to-Host)** assessment.
- [ ] Host PostgreSQL 16 & storage strictly inside **India data centres** with AES-256 volume encryption (`sslmode=require`).
- [ ] Configure host NTP sync to **`time.nic.in`** / **`time.nplindia.org`**.
- [ ] Set `COOKIE_SECURE=true`, strong 64-byte `SECRET_KEY`, remove `mailpit`, enable `AV_SCAN_ENABLED=true` with ClamAV, and configure bank SMTP relay.
- [ ] Complete scheduled **DR drill** and backup restoration test.
