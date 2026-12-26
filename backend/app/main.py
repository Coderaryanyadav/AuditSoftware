import shutil
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from app.core.database import AsyncSessionLocal
from app.api.v1 import (
    admin,
    ai,
    audit_logs,
    auth,
    automation,
    execution,
    governance,
    planning,
    remediation,
    search,
    universes,
)
from app.core.config import get_settings
from app.core.security_headers import SecurityHeadersMiddleware

settings = get_settings()

app = FastAPI(title="SFB RBIA Production API", version="1.0.0")
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["*"],
)


@app.get("/health")
@app.get("/healthz")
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
    except Exception:
        return JSONResponse(status_code=503, content={"status": "not_ready", "database": "error"})

    usage = shutil.disk_usage("/")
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
