# Phase 1 REST API Specification (`/api/v1`)

## Authentication
- `POST /api/v1/auth/request-otp` — Request 6-digit OTP (3 req / 15 min per email/IP; domain whitelist enforced)
- `POST /api/v1/auth/verify-otp` — Verify OTP (max 3 attempts); sets `HttpOnly`, `Secure`, `SameSite=Strict` cookie (30-min sliding timeout)
- `GET /api/v1/auth/me` — Current session principal & expiry
- `POST /api/v1/auth/logout` — Revoke current session cookie
- `POST /api/v1/auth/magic-links` — Issue scoped Tier 2 Magic Link (`IND`, `OBS`, `ACT`; 7-day TTL)
- `POST /api/v1/auth/magic-links/{id}/resend` — Revoke prior link & issue new token
- `GET /api/v1/auth/magic/{token}` — Email-bot safe neutral landing metadata
- `POST /api/v1/auth/magic/{token}/request-otp` — Human-triggered 6-digit OTP dispatch
- `POST /api/v1/auth/magic/{token}/verify-otp` — Issue strictly scoped session for single `target_record_id`

## Smart Search
- `GET /api/v1/search?q=...` — Resolves `"OBS 14"`, `"14"`, or exact 18-char IDs across modules (`is_audit_function = TRUE`)

## Audit Trail
- `GET /api/v1/audit-logs` — Filter by `actor`, `date_from`, `date_to`, `audit_id`, `record_id`, `action_type`
- `GET /api/v1/audit-logs/export?format=csv|pdf` — Export filtered logs (logged as `EXPORT`)

## Custom Fields
- `GET /api/v1/custom-fields` — List active definitions (`ENT`, `AUD`, `OBS`)
- `POST /api/v1/custom-fields` — Create field (`HIA_CAE` only)
- `DELETE /api/v1/custom-fields/{field_id}` — Soft-delete field (`HIA_CAE` only)
- `POST /api/v1/custom-fields/validate` — Validate `custom_data` JSONB using `Decimal` precision

## Admin
- `GET /api/v1/admin/users` — List whitelisted Tier 1 users + `audit_tenure_start_date`
- `POST /api/v1/admin/users` — Whitelist user (`HIA_CAE` / `Sys_Admin`)
- `GET /api/v1/admin/domains` — List whitelisted domains
- `POST /api/v1/admin/domains` — Add domain or toggle `is_external_vendor_override` (`HIA_CAE` only)
