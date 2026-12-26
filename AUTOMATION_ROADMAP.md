# SENTINEL RBIA — Automation Roadmap

High-leverage automations that can be layered onto the current FastAPI + PostgreSQL 16 + Next.js 14 stack:

## 1. Database & Compliance Automation
- **Auto-Create Monthly `audit_logs` Partitions**: Scheduled startup/cron job that creates the next 12 monthly `RANGE (timestamp_utc)` partitions automatically so `INSERT` never fails at month-end rollover.
- **36-Month Regulatory Ceiling Alerts**: Daily background check emailing `HIA_CAE` when any `ENT` hits 30 / 33 / 36 months since `last_closed_audit_date`.
- **Auto-Due-Date Escalation Reminders**: Automated SMTP reminders (7 days before due, on due date, and overdue `0–30` / `31–60` / `>60` days) to Observation Owners and Action Owners.
- **Extension Abuse Auto-Flag**: Automatically surface any `OBS` with `extension_count >= 2` into the quarterly ACB Governance Pack watchlist.

## 2. Fieldwork & Evidence Automation
- **MIS / CBS Data Connectors**: Pull raw quantitative metrics (change counts, deposits/advances, open RBI AFI counts, budget variance %) directly into `ERA` instead of manual entry.
- **Automated Evidence Hashing & Virus Scan**: Stream-scan uploaded `IND` evidence files before computing server-side `SHA-256` and storing in WORM object storage (S3 Object Lock / MinIO).
- **Bulk Magic-Link Dispatch & Auto-Reminders**: One-click dispatch of Scoped Magic Links for all open `IND` items inside an `AUD`.

## 3. AI Co-Pilot Automation (Private On-Prem / Zero-Data-Retention LLM)
- **Circular-to-CRCIC Auto-Ingestion**: Background worker parsing uploaded PDF/DOCX circulars into `STD` clauses, drafting `CAU → RSK → CTR → IND → CHK` chains, and running pgvector deduplication (`similarity >= 0.80`).
- **Evidence Gap Pre-Screening**: Automatically cross-check uploaded `IND` files against `CTR` and `STD` requirements and draft Raising Workpaper notes for auditor review.
- **Draft Finding & SMART MAP Polishing**: Pre-draft `OBS` (Criteria + Condition + 5-Whys RCA) from failed `CHK` steps and polish vague Auditee comments into SMART Action Plans without altering facts.

## 4. Reporting & CI/CD Automation
- **Scheduled Quarterly ACB Board Pack**: Auto-generate and archive the 5-Slide `.pptx` / `.pdf` ACB Governance Pack at quarter-end.
- **Live PostgreSQL CI Gate**: Run `alembic upgrade head`, `pytest`, `npx tsc --noEmit`, and `npm run build` automatically on every commit.
