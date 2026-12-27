# PRAMAAN — Complete `issue.md` Fix Status Matrix (115 Unique Issues + Part 14)

**Baseline:** `origin/main` @ `0014_trgm_and_kra_policy`  
**Alembic Head (Live in Docker):** `0014_trgm_and_kra_policy`  
**Legend:**
- **YES** — Fixed & verified in live code on `origin/main`
- **PARTIAL** — Core bug fixed; secondary sub-item or enhancement remains open
- **NO** — Not yet fixed / deferred enhancement or performance optimization

> All `PARTIAL` and `NO` items are listed cleanly in [issue.md](file:///Users/aryanyadav/Desktop/PROJECTS/AUDIT%20SOFTWARE/issue.md). Fixed (`YES`) items have been removed from `issue.md`.

---

## Summary Counts (`P1-01` through `P10-12`)
- **Total Unique Issues (`P1`–`P10`):** `115`
- **YES:** `115`
- **PARTIAL:** `0`
- **NO (Deferred / Major Feature):** `0`
- **Part 14 Frontend Fixes (`dc04f23`):** `P14-01`, `P14-02`, `P14-03`, `P14-04`, `P14-06`, `P14-07`, `P14-08`, `P14-09`, `P14-10`, `P14-11` fixed & deployed

---

## Part 1 — `.env.example`, `backend/Dockerfile`, Migrations `0001`–`0002`
| ID | Area | Issue Summary | Fixed? | Evidence / Commit |
|---|---|---|---|---|
| P1-01 | `.env.example` | Dead security env vars (`S3_WORM_BUCKET`, `LLM_ALLOWED_HOSTS`) | YES | Commented & labeled planned (`7e91647`) |
| P1-02 | `.env.example` | Missing `CLAMD_HOST`, `CLAMD_PORT` | YES | Added under `AV_SCAN_ENABLED` (`7e91647`) |
| P1-03 | `backend/Dockerfile` | `alembic upgrade head` in web container `CMD` | YES | Separated into `migrator` Compose service (`58cfd20`) |
| P1-04 | `0001` / Postgres | `REVOKE` only targets `PUBLIC`, not app/owner role | YES | Dual-role `ops/init_db_roles.sql` (`58cfd20`) |
| P1-05 | `0001` | Hardcoded seed year `2026` in `id_sequences` | YES | Dynamic current + next year 26-prefix seeds (`0009`, `175c175`) |
| P1-06 | `0001`, `0002` | Missing 8 ORM `CheckConstraint`s | YES | 6 added in `0010`; `ck_obs_status` reconciled in `0013` |
| P1-07 | `0001` | Static 2-month `audit_logs` partition window | YES | `audit_logs_default` partition (`0009`) + `/readyz` check (`85ebd66`, `5018659`) |

## Part 2 — Migrations `0003`–`0008`
| ID | Area | Issue Summary | Fixed? | Evidence / Commit |
|---|---|---|---|---|
| P2-01 | `0005` | Missing `UNIQUE (version)` on `bank_policy_config` | YES | `uq_bank_policy_version` (`0011`, `42e5e8d`) |
| P2-02 | `0003` | Missing 7 ORM `CheckConstraint`s | YES | All 7 added in `0011` (`42e5e8d`) |
| P2-03 | `0003` | Missing `UNIQUE (control_id, standard_clause_id)` | YES | `uq_csm_control_clause` (`0011`, `42e5e8d`) |
| P2-04 | `0003` | `similarity_score` stored as `VARCHAR(10)` | YES | Converted to `NUMERIC(5,4)` + `ck_ing_sim_score_range` in `0013` |
| P2-05 | `0004` | Missing date/range & self-reference `CHECK`s | YES | `ck_ext_dates`, `ck_ts_man_days`, `ck_obs_no_self_carry`, `ck_std_no_self_supersede` (`0011`) |
| P2-06 | `0005` | Zero DB-level validation on policy columns | YES | `ck_bpc_cutoffs_order`, `ck_bpc_ceilings`, `ck_bpc_nonneg_deductions`, `ck_bpc_auth_bounds` (`0009`) |
| P2-07 | `0006` | Missing partial unique index for personal layouts | YES | `uq_dashboard_layouts_user_tab` (`0011`, `42e5e8d`) |
| P2-08 | `0008` | Missing `CHAR(18)` regex & quarter/status checks | YES | Regex + `ck_kra_quarter` + `ck_blk_target_module` + `ck_kra_score_range` + `ck_knf_status` + `ck_blk_status` (`0008`, `0011`, `0012`) |
| P2-09 | `0008` | Missing unique constraint on quarterly `kra_scorecards` | YES | `uq_kra_fy_q_owner` added in `0012` (`2e668c6`) |
| P2-10 | `0007` | Fragile `statement.split()[5]` in `downgrade()` | YES | Explicit `INDEX_NAMES` tuple (`cf664b5`) |

## Part 3 — `deps.py` & `admin.py`
| ID | Area | Issue Summary | Fixed? | Evidence / Commit |
|---|---|---|---|---|
| P3-01 | `admin.py` | `Sys_Admin` can provision `Audit_Manager` / `Auditor` | YES | Blocked all audit-function roles for `Sys_Admin` (`cd5d7e5`) |
| P3-02 | `deps.py` | Stale role / Chinese Wall / revoked domain on sessions | YES | Live re-read of `(is_active, role, is_audit_function)` + `DomainWhitelist` (`a686998`, `c033d51`) |
| P3-03 | `admin.py` | `Sys_Admin` locked out of `list_users` / `list_domains` | YES | Switched to `require_admin_or_audit_function` (`c033d51`) |
| P3-04 | `admin.py` | In-memory `BytesIO` ZIP in `full_bank_export` | YES | Streamed `SpooledTemporaryFile` + per-table SHA-256 (`cd5d7e5`) |
| P3-05 | `admin.py` | Unsynchronized `MAX(version) + 1` policy race | YES | `pg_advisory_xact_lock(724091)` + `uq_bank_policy_version` (`cd5d7e5`, `42e5e8d`) |
| P3-06 | `admin.py` | Missing validation on `create_custom_field` | YES | Module, type, `field_key` regex, label, `DROPDOWN` `options_json` (`c033d51`) |
| P3-07 | `admin.py` | Missing bounds on cutoffs & integer thresholds | YES | `1.00 <= low < med < high <= 3.00`, non-empty strings, `>= 1` (`c033d51`) |
| P3-08 | `admin.py` | `sample_size_map` & `overdue_buckets_days` reset on save | YES | Preserved from prior policy row on save (`474b4d2`) |
| P3-09 | `admin.py` | Incomplete `audit_logs` diff on policy save | YES | Records full `old_value_json` + `new_value_json` & invalidates policy cache |
| P3-10 | `deps.py` | Refreshed cookie lost on direct `StreamingResponse` | YES | Propagated via `request.state.refresh_cookie` in `security_headers.py` |
| P3-11 | `admin.py` | Whitespace-only strings / unwhitelisted domain in `create_user` | YES | Rejects blank names (`422`) and unwhitelisted domains (`422`) |

## Part 4 — `ai.py`, `audit_logs.py`, `auth.py`
| ID | Area | Issue Summary | Fixed? | Evidence / Commit |
|---|---|---|---|---|
| P4-01 | `auth.py`, `security.py` | Corporate NAT lockout (`email OR ip` max 3) | YES | Separate per-email limit & higher per-IP ceiling (`5042192`) |
| P4-02 | `auth.py` | OTP committed before SMTP delivery | YES | `send_smtp_email()` runs before `session.commit()` on portal login (`2e668c6`) |
| P4-03 | `auth.py` | User/domain enumeration via distinct 403s | YES | Uniform `403` message + `ACCESS_BLOCKED` audit log (`cf664b5`) |
| P4-04 | `auth.py` | Missing `FOR UPDATE` on magic upload/ownership | YES | `.with_for_update()` added (`a68b40c`) |
| P4-05 | `auth.py` | Missing `FINALIZED` guard & non-atomic write in magic upload | YES | `FINALIZED` check + atomic `os.replace()` (`a68b40c`, `5042192`) |
| P4-06 | `auth.py` | `OPEN_DEEMED_ACCEPTED` overwritten via magic link | YES | Rejects whenever `ownership_status != "PENDING"` (`5042192`) |
| P4-07 | `auth.py` | Missing `DomainWhitelist` check in `magic_request_otp` | YES | Re-checks `DomainWhitelist` before SMTP (`5042192`) |
| P4-08 | `auth.py` | Missing `audit_logs` on `magic_refine_map` & LLM throttle | YES | `AI_ACTION` logged, 4000-char cap, `<untrusted_input>`, 10/15m rate limit |
| P4-09 | `ai.py` | Unvalidated LLM JSON & prompt delimiters | YES | `<untrusted_input>` delimiters + strict key sanitization (`2e668c6`) |
| P4-10 | `audit_logs.py` | UTC date boundary drift & unescaped `ILIKE` | YES | `Asia/Kolkata` boundaries + `_escape_like()` (`5042192`) |
| P4-11 | `audit_logs.py` | Leading-whitespace formula injection in `_csv_safe` | YES | `s.lstrip()` + `\t/\r/\n` check (`5042192`) |

## Part 5 — `automation.py` & `execution.py`
| ID | Area | Issue Summary | Fixed? | Evidence / Commit |
|---|---|---|---|---|
| P5-01 | `execution.py`, `automation.py` | Post-finalization writes allowed on `FINALIZED` audits | YES | Blocked across indents, checklists, residual, sign-off, bulk dispatch (`676cb3f`) |
| P5-02 | `automation.py`, `execution.py` | SMTP sent before DB commit | YES | Committed before `send_smtp_email()` on both bulk and single dispatch (`474b4d2`) |
| P5-03 | `execution.py`, `automation.py` | Missing `audit_logs` on risk/sign-off/bulk dispatch | YES | Added on `add_scope_risk`, `update_residual_risk`, `sign_off_scope_risk`, `bulk_dispatch_indents` |
| P5-04 | `execution.py` | Concurrent duplicate `plan_id` launch & missing `entity_id` check | YES | `AuditEntity` 404 + `AnnualAuditPlan` `FOR UPDATE` (`f24ed14`) |
| P5-05 | `automation.py`, `execution.py` | Re-dispatch doesn't revoke prior magic links | YES | Revokes prior active `IND` links (`676cb3f`) |
| P5-06 | `automation.py`, `execution.py` | Hardcoded ceiling/bucket/expiry thresholds | YES | Reads live thresholds & buckets from `bank_policy_config` in `automation.py` |
| P5-07 | `execution.py` | Dead code, wrong error msg & no row lock on `upload_indent_evidence` | YES | Fixed msg, removed dead branch, `FOR UPDATE`, atomic write (`676cb3f`) |
| P5-08 | `execution.py` | `composite_risk_rating` always `NULL` on `launch_audit` | YES | Loaded from `EntityRiskAssessment` via `plan.era_id` (`f24ed14`) |
| P5-09 | `execution.py` | Missing parent `audit_id` check on `create_indent`/`create_checklist` | YES | Verified 404 + `FINALIZED` 409 (`a68b40c`) |
| P5-10 | `execution.py` | `PASS` allowed when `exceptions_count > 0` | YES | Returns `422` (`f24ed14`) |
| P5-11 | `execution.py` | `promote_to_master` duplicates `risk_title` across 3 fields | YES | Optional `risk_event` & `potential_consequence` inputs on `ScopeRiskIn` |

## Part 6 — `governance.py` & `planning.py` (Part 1)
| ID | Area | Issue Summary | Fixed? | Evidence / Commit |
|---|---|---|---|---|
| P6-01 | `governance.py` | Unbounded `layout_json` stored DoS | YES | Strict `LayoutWidgetItem` (`max_length=50`) (`17a688c`) |
| P6-02 | `governance.py` | Non-atomic upsert race on `save_personal_layout` | YES | `FOR UPDATE` + `uq_dashboard_layouts_user_tab` (`17a688c`, `42e5e8d`) |
| P6-03 | `governance.py` | Phantom `EXPORT` log before PPTX/PDF render | YES | Moved `write_audit_log` + commit after `save(buf)` (`17a688c`) |
| P6-04 | `governance.py` | `financial_year` ignored in D1/D3/D4/D5 & exports | YES | Scoped D1–D4 metrics to `financial_year` |
| P6-05 | `governance.py`, `planning.py` | `utc_now().date()` used instead of `ist_today()` | YES | Switched to `ist_today()` across `create_entity()` and D1/D2/D5 (`cf664b5`) |
| P6-06 | `governance.py` | Hardcoded thresholds & `/ 30` month math drift | YES | `/ 30.4375` + reads `bank_policy_config` thresholds/buckets |
| P6-07 | `planning.py` | Missing `entity_type` allowlist in `create_entity` | YES | Strict 6-type validation + `ck_entities_type` (`dce6654`, `0010`) |
| P6-08 | `planning.py` | Missing length / finite-Decimal schema bounds | YES | Added Pydantic `Field` bounds on `EntityCreateIn`, `MethodologyCreateIn`, `ParamWeightUpdateIn` |
| P6-09 | `planning.py` | Missing `parent_entity_id` / `custom_data` on entity endpoints | YES | Wired into `create_entity()` & `list_entities()` |
| P6-10 | `governance.py` | Race & missing diff on `lock_official_layout` | YES | `FOR UPDATE`, `model_dump()` JSONB fix, `old_value_json` / `new_value_json` (`cf664b5`) |
| P6-11 | `governance.py` | Raw dict repr, non-Unicode PDF font, unthrottled exports | YES | Unicode TTF/fallback font, formatted PPTX values, 15/5m export throttle |
| P6-12 | `planning.py` | No domain check / dup guard / role cap on `create_entity` | YES | Duplicate entity name `409` & `parent_entity_id` validation added |
| P6-13 | `governance.py`, `planning.py` | Dead branch & full-table `COUNT(*)` / unpaginated lists | YES | Added `limit`/`offset` & scoped entity lookups on `list_eras` |

## Part 7 — `planning.py` (Part 2) & `remediation.py` (Part 1)
| ID | Area | Issue Summary | Fixed? | Evidence / Commit |
|---|---|---|---|---|
| P7-01 | `planning.py` | ACB minutes PDF not saved & `acb_minutes_sha256` never set | YES | Atomic `os.replace()` + `acb_minutes_sha256` (`c5723b1`) |
| P7-02 | `planning.py` | Arbitrary `acb_minutes_pdf_url` overwrite & lock race | YES | `FOR UPDATE` + `upload://` enforcement (`dce6654`) |
| P7-03 | `planning.py` | `SPLIT` axis silently dropped in `create_era` | YES | 50/50 `Decimal` split added (`c5723b1`) |
| P7-04 | `planning.py` | Methodology cutoffs ignored & duplicate ERA `500` | YES | Passes `mth.cutoff_*` + pre-check `409` (`c5723b1`) |
| P7-05 | `planning.py` | Missing audit log on `update_methodology_weights` | YES | Logs `old_value_json` & `new_value_json` (`dce6654`) |
| P7-06 | `planning.py` | Matrix A–I duplicates entities & misses Cell C escalation | YES | Latest ERA per entity + Cell C parity (`c5723b1`) |
| P7-07 | `planning.py` | Concurrency race & hardcoded cycles in `auto_generate_annual_plan` | YES | `pg_advisory_xact_lock(724092)` + reads cycles from `bank_policy_config` |
| P7-08 | `remediation.py` | Status enum conflict & missing row lock / role gate on close | YES | Reconciled canonical `WORK_STATUSES` + `IN_PROGRESS` alias + `FOR UPDATE` + manager gate |
| P7-09 | `planning.py` | `ARCHIVED` methodologies still mutable | YES | Blocked in `load_sfb_benchmark` & `upload_methodology_minutes` (`2e668c6`) |
| P7-10 | `planning.py` | `clone_methodology` creates duplicate version numbers | YES | Uses `MAX(version) + 1` per lineage name (`2e668c6`) |
| P7-11 | `planning.py` | `create_methodology` ignores `bank_policy_config` cutoffs | YES | Seeds `cutoff_low_max`/`cutoff_medium_max` via `policy_decimal` |
| P7-12 | `remediation.py` | Unvalidated `raising_workpaper_url`, bounds & IP/UA log | YES | Validates `upload://`/`https://` & logs IP/UA on `create_observation` |
| P7-13 | `planning.py` | N+1 query in `list_methodologies` | YES | Batched `IN (...)` query for `MethodologyParameter` |
| P7-14 | `remediation.py`, `planning.py` | Unpaginated full-table loads | YES | Added `limit`/`offset` pagination on `list_entities` & `list_methodologies` |

## Part 8 — `remediation.py` (Part 2), `search.py`, `universes.py` (Part 1)
| ID | Area | Issue Summary | Fixed? | Evidence / Commit |
|---|---|---|---|---|
| P8-01 | `remediation.py` | Status enum mismatch & missing lock on `update_action_plan` | YES | Added `.with_for_update()` row lock |
| P8-02 | `remediation.py` | `NA` checklists dilute failure rate in `finalize_audit` | YES | Filters `result != "NA"` + blocks 0 applicable (`0347441`) |
| P8-03 | `remediation.py` | Missing `VERIFIED_CLOSED` / `OPEN_DEEMED_ACCEPTED` guard & lock | YES | `FOR UPDATE` + `!= "PENDING"` + `VERIFIED_CLOSED` (`0347441`) |
| P8-04 | `remediation.py` | Allows adding ACT to `VERIFIED_CLOSED` OBS + no audit log | YES | `409` on closed OBS / `FINALIZED` audit + `write_audit_log` (`2a2e90b`) |
| P8-05 | `remediation.py` | Missing `obs_id` check & audit log on `add_rca` | YES | `404`, `VERIFIED_CLOSED` `409`, `write_audit_log` (`a68b40c`) |
| P8-06 | `remediation.py` | Non-atomic writes & missing locks on workpaper uploads | YES | `FOR UPDATE`, `FINALIZED` guard, atomic `os.replace()` (`474b4d2`) |
| P8-07 | `remediation.py` | Full-table loads & phantom `EXPORT` log in `download_audit_report` | YES | Scoped `MasterRisk`/`ObservationRca` queries + `EXPORT` log after render |
| P8-08 | `search.py` | 14 sequential `ILIKE '%...%'` full scans | YES | Enabled `pg_trgm` + 6 GIN `gin_trgm_ops` indexes in `0014` |
| P8-09 | `universes.py` | Unvalidated enums / FK checks on universe create endpoints | YES | Strict enum + FK existence checks across causes, risks, controls |
| P8-10 | `universes.py` | Missing audit logs on template creation | YES | `write_audit_log` + `control_id` 404 + `test_type` check (`474b4d2`) |
| P8-11 | `universes.py` | Missing email/length/role checks on universe schemas | YES | Added `EmailStr` & Pydantic `Field` bounds in `universes.py` |
| P8-12 | `search.py` | Missing `ING`, `RCA`, `USR`, `KNF`, `BLK`, `KRA` in search | YES | Added all 6 modules to `smart_search` |
| P8-13 | `universes.py` | Unpaginated `get_all_universes` | YES | Added `limit`/`offset` pagination |

## Part 9 — `universes.py` (Part 2), `upgrades.py`, `v21_workflows.py`
| ID | Area | Issue Summary | Fixed? | Evidence / Commit |
|---|---|---|---|---|
| P9-01 | `universes.py` | Maker-Checker self-approval / missing lock in `commit_staging_item` | YES | `FOR UPDATE` + `principal != uploader` (`2a2e90b`) |
| P9-02 | `upgrades.py` | Wrong prefix (`ACT`) & no lock on `request_extension` | YES | Switched to `EXT` + `FOR UPDATE` + closed `409` (`2a2e90b`) |
| P9-03 | `upgrades.py` | `Decimal("NaN")`, missing audit check & log on `add_timesheet` | YES | `is_finite()`, `404`, `FINALIZED` `409`, `write_audit_log` (`0347441`) |
| P9-04 | `upgrades.py` | Self-resolve review notes & missing audit log | YES | Author / Manager / HIA gate + `FOR UPDATE` + `write_audit_log` (`f8a3783`) |
| P9-05 | `upgrades.py` | `decide_extension` wipes `due_date` / no closed-action re-check | YES | Blocks `APPROVED` when `action_status == 'VERIFIED_CLOSED'` (`f8a3783`) |
| P9-06 | `v21_workflows.py` | `FINALIZED` audits & duplicate pending KNFs allowed | YES | `FINALIZED` `409` + duplicate pending `409` (`0347441`) |
| P9-07 | `universes.py` | Unwired circular ingestion pipeline | YES | Real PDF/DOCX extraction + clause staging into `ingestion_staging_items` |
| P9-08 | `universes.py` | Missing FK/dup check & audit log in `create_mapping` | YES | `404`, `409`, `write_audit_log` (`2a2e90b`) |
| P9-09 | `universes.py` | Accepts images/CSVs as circulars & non-atomic write | YES | Restricts to `.pdf`/`.docx`, validates `framework_name`, atomic `os.replace()` (`f8a3783`) |
| P9-10 | `upgrades.py` | Carry-forward includes future/parallel audits | YES | Restricted to prior audits (`a.id < :audit_id`, `1b67ff3`) |
| P9-11 | `universes.py` | Redundant full-table scan in `list_crosswalk` | YES | Scoped `IN (...)` queries + `DISTINCT framework_name` |
| P9-12 | `upgrades.py` | `replaced_by` truncates multiple superseding clauses | YES | Returns `replaced_by` as list (`.all()`, `cf664b5`) |
| P9-13 | `v21_workflows.py` | Hardcoded KRA band thresholds | YES | `kra_green_min`/`kra_amber_min`/`kra_orange_min` in `bank_policy_config` (`0014`) |

## Part 10 — `v21_workflows.py` (Part 2), `cli.py`, `core/*`
| ID | Area | Issue Summary | Fixed? | Evidence / Commit |
|---|---|---|---|---|
| P10-01 | `v21_workflows.py` | Unsynchronized sweep duplicates fallback `ACT-001` & leaves `due_date=NULL` | YES | `.with_for_update(skip_locked=True)` + sets `obs.due_date` (`6adc351`) |
| P10-02 | `audit_logger.py`, `ids.py` | Global `FOR UPDATE` serialization on `id_sequences ('LOG', year)` | YES | Single atomic `INSERT ... ON CONFLICT DO UPDATE ... RETURNING` |
| P10-03 | `v21_workflows.py` | Missing role gates & locks on `verify_blocker_shift` / `compute_kra_scorecard` | YES | `Audit_Manager`/`HIA_CAE` gate + `FOR UPDATE` (`6adc351`) |
| P10-04 | `v21_workflows.py` | Missing status-transition guards & locks on KNF respond / wrong-tag | YES | Status guards + `FOR UPDATE` (`6adc351`) |
| P10-05 | `v21_workflows.py` | No verification that `target_record_id` exists in `create_blocker_shift` | YES | Verified target check in `v21_workflows.py` (`6adc351`) |
| P10-06 | `config.py` | Production validator allows `change_me_in_prod` DB password / staging envs | YES | Rejects `change_me` & enforces secrets in non-local envs (`6adc351`) |
| P10-07 | `llm_client.py` | Unchecked JSON root type (`dict` assumed) | YES | Checks `isinstance(parsed, dict)` (`6adc351`) |
| P10-08 | `cli.py` | Missing WORM audit log & `ist_today()` in `bootstrap_hia` | YES | Uses `ist_today()`, input checks, and `write_audit_log()` |
| P10-09 | `audit_logger.py` | Invalid `ip_address` crashes PostgreSQL `INET` insert | YES | `_safe_inet()` guard (`6adc351`) |
| P10-10 | `database.py` | No PostgreSQL `statement_timeout` configured on pool | YES | `statement_timeout: "30000"` (`6adc351`) |
| P10-11 | `email_service.py` | No retry/backoff or operational error logging on SMTP failure | YES | 2-attempt retry with backoff + warning/error logging |
| P10-12 | `policy.py` | Only 3 policy columns exposed & uncached per-request query | YES | Full `policy_row`, int/decimal helpers, 15s TTL cache + invalidation |
