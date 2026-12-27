# API Documentation — PRAMAAN

All business endpoints are mounted under `/api/v1` in `backend/app/main.py`.
OpenAPI UI (`/docs`, `/redoc`, `/openapi.json`) is enabled only in non-production environments (or when `ENABLE_API_DOCS=true`).

## Health & Readiness
- `GET /health` / `GET /healthz` — Liveness & adapter status (no secrets).
- `GET /readyz` — Database ping, `alembic_head` match against `EXPECTED_ALEMBIC_HEAD`, and upload-volume disk space check.

## Mounted v1 Routers (13)
| Router File | Domain |
|---|---|
| `auth.py` | Tier 1 Email-OTP login/verify/logout, Tier 2 Magic-Link neutral landing/OTP/upload/AI refine |
| `admin.py` | Users, Domain Whitelist, Custom Fields, `bank_policy_config`, Foundation summary, Full-bank ZIP export |
| `audit_logs.py` | WORM audit log filtering (IST dates, case-insensitive `record_id`) & CSV export |
| `automation.py` | 36-month ceiling alerts, overdue triggers, bulk indent dispatch, partition maintenance |
| `planning.py` | Entities (`ENT`), Methodologies (`MTH`), ERA scoring (`ACB_APPROVED_LOCKED` required), Annual Plans (`PLN`) |
| `governance.py` | 5-tab ACB Governance Portal (`D1–D5`), layout persistence, PPTX/PDF Board pack exports |
| `universes.py` | 5 CRCIC master universes, standards crosswalk (`STD`/`CSM`), AI circular ingestion (`ING`) |
| `execution.py` | Audit launch (`AUD`), M×F scope risks, sign-offs (reset on residual change), indents (`IND`), checklists (`CHK`) |
| `remediation.py` | Observations (`OBS`), Action Plans (`ACT`), dual workpapers, 100-point rating & finalize/report downloads |
| `search.py` | Smart ID search across modules |
| `ai.py` | On-prem LLM adapters (returns `503` when `LLM_BASE_URL` is unset — never mock output) |
| `upgrades.py` | Extensions, review notes, timesheets, carry-forward observations |
| `v21_workflows.py` | **v2.1:** `KNF` kickoff nominations, `BLK` blocker-shifts, `KRA` scorecards, `/zero-stall/run` sweep |

## v2.1 Endpoints (`/api/v1/v21`)
- `POST /kickoff`, `GET /kickoff`
- `POST /kickoff/{knf_db_id}/respond`
- `POST /kickoff/{knf_db_id}/wrong-tag`
- `POST /blockers`, `GET /blockers`
- `POST /blockers/{blk_db_id}/verify` (Maker-Checker enforced)
- `POST /kra/compute`, `GET /kra`
- `POST /zero-stall/run` (Hour-73 KNF auto-fallback, 48h wrong-tag revert, Day-5 `OPEN_DEEMED_ACCEPTED` + fallback `ACT-001`)
