# Bank CISO / VAPT Pre-Go-Live Checklist

Mapped to **RBI (SFBs – Internal Audit Function) Directions 2026**, **RBI (SFBs – Cybersecurity, Technology: Risk, Resilience & Assurance) Directions 2026**, **RBI IT Outsourcing Directions 2023**, **CERT-In Directions 2022**, **DPDP Act 2023**, and **OWASP Top 10**.

| Control Area | Implementation | Status |
| :--- | :--- | :--- |
| Zero Password Storage | Passwordless Email OTP + Scoped Magic Links; zero `password_hash` columns | Implemented |
| OWASP Security Headers | `HSTS`, `CSP`, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, `Permissions-Policy` in FastAPI & Next.js | Implemented |
| CSRF Defense | Strict `Origin` validation on all mutating HTTP methods | Implemented |
| Request Correlation & Safe Errors | `X-Request-ID` on every response; generic HTTP `500` returning only `request_id` | Implemented |
| File Upload Hardening | Extension allowlist, magic-byte MIME sniffing, 25 MB cap, UUID filenames, server-side `SHA-256`, `AV_SCAN_ENABLED` hook | Implemented |
| SSRF / AI Guardrail | `is_safe_llm_url` blocks cloud metadata IPs (`169.254.169.254`, `metadata.google.internal`) | Implemented |
| Immutable Audit Trail | Partitioned `audit_logs` with `REVOKE UPDATE, DELETE, TRUNCATE` & `WORM_VIOLATION` trigger | Implemented |
| Clean Exit / Data Portability | `HIA_CAE`-only `POST /api/v1/admin/full-bank-export` returning full DB ZIP + manifest | Implemented |
| Zero Hard Deletes | Business records (`ENT`, `MTH`, `ERA`, `PLN`, `AUD`, `CAU`, `RSK`, `CTR`, `OBS`, `ACT`, `RCA`) have no hard-DELETE API routes | Implemented |
| Supply-Chain Pinning | Exact pinned versions in `backend/requirements.txt` & `frontend/package.json` | Implemented |
| Air-Gapped Readiness | Zero Google Fonts / external CDNs in `frontend/src/app/layout.tsx` | Implemented |
| Non-Root Containers | Both `backend/Dockerfile` and `frontend/Dockerfile` run as `USER appuser` | Implemented |
| Pre-Go-Live Bank Actions | CERT-In empanelled VAPT sign-off, India DC hosting, production TLS cert, ClamAV daemon, NIC/NPL NTP sync | Bank Infra |
