import logging
import os
import shutil
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.api.v1 import (
    admin,
    ai,
    audit_logs,
    auth,
    automation,
    enterprise,
    execution,
    governance,
    planning,
    remediation,
    search,
    universes,
    upgrades,
    v10_workbook,
    v21_workflows,
)
from app.core.config import get_settings
from app.core.database import AsyncSessionLocal, engine
from app.core.security_headers import SecurityHeadersMiddleware
from app.core.time_utils import utc_now

settings = get_settings()
logger = logging.getLogger("sfb_rbia.main")
EXPECTED_ALEMBIC_HEAD = "0026_drop_unused_optional_tables"


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Ensure next 12 monthly audit_logs WORM partitions exist on startup."""
    try:
        now = utc_now()
        async with AsyncSessionLocal() as session:
            for i in range(12):
                y1, m1 = automation._month_add(now.year, now.month, i)
                y2, m2 = automation._month_add(now.year, now.month, i + 1)
                part_name = f"audit_logs_{y1}_{m1:02d}"
                await session.execute(
                    text(
                        f"CREATE TABLE IF NOT EXISTS {part_name} PARTITION OF audit_logs "
                        f"FOR VALUES FROM ('{y1}-{m1:02d}-01 00:00:00+00') TO ('{y2}-{m2:02d}-01 00:00:00+00');"
                    )
                )
            await session.commit()
            # Keep id_sequences monotonically ahead of existing display_ids (constant allowlisted SQL, zero f-strings)
            _SYNC_SQL: tuple[tuple[str, str], ...] = (
                ("USR", "INSERT INTO id_sequences (prefix, year, last_val) SELECT :pfx, CAST(split_part(display_id, '-', 2) AS int), MAX(CAST(split_part(display_id, '-', 3) AS bigint)) FROM users WHERE display_id ~ :pat GROUP BY split_part(display_id, '-', 2) ON CONFLICT (prefix, year) DO UPDATE SET last_val = GREATEST(id_sequences.last_val, EXCLUDED.last_val)"),
                ("ENT", "INSERT INTO id_sequences (prefix, year, last_val) SELECT :pfx, CAST(split_part(display_id, '-', 2) AS int), MAX(CAST(split_part(display_id, '-', 3) AS bigint)) FROM audit_entities WHERE display_id ~ :pat GROUP BY split_part(display_id, '-', 2) ON CONFLICT (prefix, year) DO UPDATE SET last_val = GREATEST(id_sequences.last_val, EXCLUDED.last_val)"),
                ("MTH", "INSERT INTO id_sequences (prefix, year, last_val) SELECT :pfx, CAST(split_part(display_id, '-', 2) AS int), MAX(CAST(split_part(display_id, '-', 3) AS bigint)) FROM rbia_methodologies WHERE display_id ~ :pat GROUP BY split_part(display_id, '-', 2) ON CONFLICT (prefix, year) DO UPDATE SET last_val = GREATEST(id_sequences.last_val, EXCLUDED.last_val)"),
                ("ERA", "INSERT INTO id_sequences (prefix, year, last_val) SELECT :pfx, CAST(split_part(display_id, '-', 2) AS int), MAX(CAST(split_part(display_id, '-', 3) AS bigint)) FROM entity_risk_assessments WHERE display_id ~ :pat GROUP BY split_part(display_id, '-', 2) ON CONFLICT (prefix, year) DO UPDATE SET last_val = GREATEST(id_sequences.last_val, EXCLUDED.last_val)"),
                ("PLN", "INSERT INTO id_sequences (prefix, year, last_val) SELECT :pfx, CAST(split_part(display_id, '-', 2) AS int), MAX(CAST(split_part(display_id, '-', 3) AS bigint)) FROM annual_audit_plans WHERE display_id ~ :pat GROUP BY split_part(display_id, '-', 2) ON CONFLICT (prefix, year) DO UPDATE SET last_val = GREATEST(id_sequences.last_val, EXCLUDED.last_val)"),
                ("AUD", "INSERT INTO id_sequences (prefix, year, last_val) SELECT :pfx, CAST(split_part(display_id, '-', 2) AS int), MAX(CAST(split_part(display_id, '-', 3) AS bigint)) FROM audits WHERE display_id ~ :pat GROUP BY split_part(display_id, '-', 2) ON CONFLICT (prefix, year) DO UPDATE SET last_val = GREATEST(id_sequences.last_val, EXCLUDED.last_val)"),
                ("IND", "INSERT INTO id_sequences (prefix, year, last_val) SELECT :pfx, CAST(split_part(display_id, '-', 2) AS int), MAX(CAST(split_part(display_id, '-', 3) AS bigint)) FROM audit_indents WHERE display_id ~ :pat GROUP BY split_part(display_id, '-', 2) ON CONFLICT (prefix, year) DO UPDATE SET last_val = GREATEST(id_sequences.last_val, EXCLUDED.last_val)"),
                ("CHK", "INSERT INTO id_sequences (prefix, year, last_val) SELECT :pfx, CAST(split_part(display_id, '-', 2) AS int), MAX(CAST(split_part(display_id, '-', 3) AS bigint)) FROM audit_checklists WHERE display_id ~ :pat GROUP BY split_part(display_id, '-', 2) ON CONFLICT (prefix, year) DO UPDATE SET last_val = GREATEST(id_sequences.last_val, EXCLUDED.last_val)"),
                ("OBS", "INSERT INTO id_sequences (prefix, year, last_val) SELECT :pfx, CAST(split_part(display_id, '-', 2) AS int), MAX(CAST(split_part(display_id, '-', 3) AS bigint)) FROM observations WHERE display_id ~ :pat GROUP BY split_part(display_id, '-', 2) ON CONFLICT (prefix, year) DO UPDATE SET last_val = GREATEST(id_sequences.last_val, EXCLUDED.last_val)"),
                ("ACT", "INSERT INTO id_sequences (prefix, year, last_val) SELECT :pfx, CAST(split_part(display_id, '-', 2) AS int), MAX(CAST(split_part(display_id, '-', 3) AS bigint)) FROM action_plans WHERE display_id ~ :pat GROUP BY split_part(display_id, '-', 2) ON CONFLICT (prefix, year) DO UPDATE SET last_val = GREATEST(id_sequences.last_val, EXCLUDED.last_val)"),
                ("RCA", "INSERT INTO id_sequences (prefix, year, last_val) SELECT :pfx, CAST(split_part(display_id, '-', 2) AS int), MAX(CAST(split_part(display_id, '-', 3) AS bigint)) FROM observation_rcas WHERE display_id ~ :pat GROUP BY split_part(display_id, '-', 2) ON CONFLICT (prefix, year) DO UPDATE SET last_val = GREATEST(id_sequences.last_val, EXCLUDED.last_val)"),
                ("LOG", "INSERT INTO id_sequences (prefix, year, last_val) SELECT :pfx, CAST(split_part(display_id, '-', 2) AS int), MAX(CAST(split_part(display_id, '-', 3) AS bigint)) FROM audit_logs WHERE display_id ~ :pat GROUP BY split_part(display_id, '-', 2) ON CONFLICT (prefix, year) DO UPDATE SET last_val = GREATEST(id_sequences.last_val, EXCLUDED.last_val)"),
            )
            for pfx, sql in _SYNC_SQL:
                await session.execute(text(sql), {"pfx": pfx, "pat": f"^{pfx}-[0-9]{{4}}-[0-9]{{9}}$"})
            await session.commit()
    except Exception:
        logger.exception("Failed to ensure monthly audit_logs partitions on startup")
    yield
    await engine.dispose()


_is_dev = settings.app_env.strip().lower() in ("development", "dev", "local")
_enable_docs = settings.enable_api_docs or _is_dev
app = FastAPI(
    title="PRAMAAN RBIA Production API",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs" if _enable_docs else None,
    redoc_url="/redoc" if _enable_docs else None,
    openapi_url="/openapi.json" if _enable_docs else None,
)
app.add_middleware(GZipMiddleware, minimum_size=1000)
app.add_middleware(SecurityHeadersMiddleware)
cors_origins = [settings.frontend_origin.rstrip("/")]
if settings.app_env.strip().lower() in ("development", "dev", "local"):
    for dev_origin in ("http://localhost:3000", "http://127.0.0.1:3000"):
        if dev_origin not in cors_origins:
            cors_origins.append(dev_origin)
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["Content-Type", "X-Request-ID", "X-Requested-With"],
)


@app.api_route("/health", methods=["GET", "HEAD"])
@app.api_route("/healthz", methods=["GET", "HEAD"])
async def health():
    return {
        "status": "ok",
        "zero_passwords": True,
        "smtp_configured": bool(settings.smtp_host),
        "llm_configured": bool(settings.llm_base_url),
    }


@app.get("/readyz")
async def readiness():
    checks: dict[str, object] = {}
    try:
        async with AsyncSessionLocal() as session:
            await session.execute(text("SELECT 1"))
            ver = (await session.execute(text("SELECT version_num FROM alembic_version LIMIT 1"))).scalar_one_or_none()
            checks["database"] = "ok"
            checks["alembic_head"] = ver or "unknown"
            if ver != EXPECTED_ALEMBIC_HEAD:
                return JSONResponse(status_code=503, content={"status": "not_ready", **checks})
            now = utc_now()
            ny, nm = automation._month_add(now.year, now.month, 1)
            cur_part = f"audit_logs_{now.year}_{now.month:02d}"
            nxt_part = f"audit_logs_{ny}_{nm:02d}"
            cur_exists = (await session.execute(text("SELECT to_regclass(:p)"), {"p": cur_part})).scalar_one_or_none()
            nxt_exists = (await session.execute(text("SELECT to_regclass(:p)"), {"p": nxt_part})).scalar_one_or_none()
            checks["audit_log_partition"] = cur_part if cur_exists else "missing"
            checks["next_audit_log_partition"] = nxt_part if nxt_exists else "missing"
            if not cur_exists or not nxt_exists:
                return JSONResponse(status_code=503, content={"status": "not_ready", **checks})
    except Exception:
        return JSONResponse(status_code=503, content={"status": "not_ready", "database": "error"})

    upload_dir = os.getenv("UPLOAD_DIR", "/app/uploads")
    usage_path = upload_dir if os.path.exists(upload_dir) else "/"
    usage = shutil.disk_usage(usage_path)
    free_pct = (usage.free * 100) // max(usage.total, 1)
    checks["disk_free_pct"] = free_pct
    if free_pct < 5:
        return JSONResponse(status_code=503, content={"status": "not_ready", **checks})
    return {"status": "ready", **checks}


app.include_router(auth.router, prefix="/api/v1")
app.include_router(admin.router, prefix="/api/v1")
app.include_router(audit_logs.router, prefix="/api/v1")
app.include_router(automation.router, prefix="/api/v1")
app.include_router(planning.router, prefix="/api/v1")
app.include_router(governance.router, prefix="/api/v1")
app.include_router(universes.router, prefix="/api/v1")
app.include_router(execution.router, prefix="/api/v1")
app.include_router(remediation.router, prefix="/api/v1")
app.include_router(search.router, prefix="/api/v1")
app.include_router(ai.router, prefix="/api/v1")
app.include_router(enterprise.router, prefix="/api/v1")
app.include_router(upgrades.router, prefix="/api/v1")
app.include_router(v10_workbook.router, prefix="/api/v1")
app.include_router(v21_workflows.router, prefix="/api/v1")
