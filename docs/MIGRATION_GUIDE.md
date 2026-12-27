# Migration Guide — PRAMAAN

## Alembic Revision Chain
| Revision | Purpose |
|---|---|
| `0001_clean_production_schema` | Core foundation tables, `id_sequences`, partitioned `audit_logs` + WORM trigger |
| `0002_rbia_modules_and_rbi_params` | RBIA entities, methodologies, Para 22 catalog, ERA, plans, audits, OBS, ACT |
| `0003_universes_execution_rca` | CRCIC master universes, crosswalk, ingestion, execution, RCA |
| `0004_competitive_upgrades` | Review notes, extensions, timesheets, carry-forward columns |
| `0005_bank_policy_config` | Versioned `bank_policy_config` table (DB-backed policy thresholds) |
| `0006_worm_truncate_and_uniques` | `TRUNCATE` WORM guard & unique constraints |
| `0007_fk_and_log_indexes` | Foreign-key & audit-log query indexes (**currently live in Docker**) |
| `0008_v21_zero_stall_and_kra` | `kickoff_nominations`, `blocker_shifts`, `kra_scorecards` (**ready to apply**) |

## Applying Pending Migrations
```bash
docker compose up --build -d backend
docker compose exec -T backend alembic upgrade head
curl -sS http://localhost:8000/readyz
```
Expected readiness payload after `0008`:
```json
{"status":"ready","database":"ok","alembic_head":"0008_v21_zero_stall_and_kra","disk_free_pct":...}
```

## Rollback Procedure
```bash
# Step back one revision (non-destructive only on empty/new v2.1 tables)
docker compose exec -T backend alembic downgrade -1

# Full DB + uploads restore from encrypted backup
./ops/restore_postgres.sh <backup-file>
```
> **Warning:** Never run `alembic downgrade` on `audit_logs` partitions in production without taking a verified backup via `./ops/backup_postgres.sh` first.
