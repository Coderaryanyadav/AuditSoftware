from __future__ import annotations

import csv
from io import StringIO

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import Principal, require_audit_function
from app.core.database import get_db
from app.core.time_utils import format_ist
from app.models.foundation import AuditLog

router = APIRouter(prefix="/logs", tags=["audit-logs"])


@router.get("")
async def list_audit_logs(
    actor_email: str | None = None,
    action_type: str | None = None,
    audit_id_context: str | None = None,
    record_id: str | None = None,
    limit: int = Query(default=100, ge=1, le=500),
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    stmt = select(AuditLog)
    if actor_email:
        stmt = stmt.where(AuditLog.actor_email.ilike(f"%{actor_email.strip()}%"))
    if action_type:
        stmt = stmt.where(AuditLog.action_type == action_type.strip().upper())
    if audit_id_context:
        stmt = stmt.where(AuditLog.audit_id_context == audit_id_context.strip().upper())
    if record_id:
        stmt = stmt.where(AuditLog.record_id == record_id.strip().upper())
    rows = (await session.execute(stmt.order_by(AuditLog.timestamp_utc.desc()).limit(limit))).scalars().all()
    return [
        {
            "display_id": r.display_id,
            "timestamp_utc": r.timestamp_utc.isoformat(),
            "timestamp_ist": format_ist(r.timestamp_utc),
            "actor_email": r.actor_email,
            "actor_role": r.actor_role,
            "audit_id_context": r.audit_id_context,
            "module_name": r.module_name,
            "record_id": r.record_id,
            "action_type": r.action_type,
            "old_value_json": r.old_value_json,
            "new_value_json": r.new_value_json,
            "ip_address": str(r.ip_address) if r.ip_address else None,
        }
        for r in rows
    ]


@router.get("/export.csv")
async def export_audit_logs_csv(
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    rows = (await session.execute(select(AuditLog).order_by(AuditLog.timestamp_utc.desc()).limit(5000))).scalars().all()
    buf = StringIO()
    writer = csv.writer(buf)
    writer.writerow(["display_id", "timestamp_ist", "actor_email", "actor_role", "module_name", "record_id", "action_type"])
    for r in rows:
        writer.writerow([r.display_id, format_ist(r.timestamp_utc), r.actor_email, r.actor_role, r.module_name, r.record_id or "", r.action_type])
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="audit_logs.csv"'},
    )
