from __future__ import annotations

import csv
from datetime import date, datetime, time
from io import StringIO
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import Principal, require_audit_function
from app.core.audit_logger import write_audit_log
from app.core.database import get_db
from app.core.time_utils import format_ist
from app.models.foundation import AuditLog

router = APIRouter(prefix="/logs", tags=["audit-logs"])


IST_TZ = ZoneInfo("Asia/Kolkata")


def _escape_like(value: str) -> str:
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _csv_safe(value: object) -> str:
    s = "" if value is None else str(value)
    stripped = s.lstrip()
    if s and (s[0] in ("\t", "\r", "\n") or (stripped and stripped[0] in ("=", "+", "-", "@"))):
        return f"'{s}"
    return s


def _apply_filters(
    stmt,
    actor_email: str | None,
    action_type: str | None,
    audit_id_context: str | None,
    record_id: str | None,
    from_date: date | None,
    to_date: date | None,
):
    if actor_email:
        stmt = stmt.where(AuditLog.actor_email.ilike(f"%{_escape_like(actor_email.strip())}%", escape="\\"))
    if action_type:
        stmt = stmt.where(AuditLog.action_type == action_type.strip().upper())
    if audit_id_context:
        stmt = stmt.where(AuditLog.audit_id_context == audit_id_context.strip().upper())
    if record_id:
        stmt = stmt.where(AuditLog.record_id.ilike(_escape_like(record_id.strip()), escape="\\"))
    if from_date:
        stmt = stmt.where(AuditLog.timestamp_utc >= datetime.combine(from_date, time.min, tzinfo=IST_TZ))
    if to_date:
        stmt = stmt.where(AuditLog.timestamp_utc <= datetime.combine(to_date, time.max, tzinfo=IST_TZ))
    return stmt


@router.get("")
async def list_audit_logs(
    actor_email: str | None = None,
    action_type: str | None = None,
    audit_id_context: str | None = None,
    record_id: str | None = None,
    from_date: date | None = None,
    to_date: date | None = None,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    stmt = _apply_filters(
        select(AuditLog), actor_email, action_type, audit_id_context, record_id, from_date, to_date
    )
    rows = (await session.execute(stmt.order_by(AuditLog.timestamp_utc.desc()).offset(offset).limit(limit))).scalars().all()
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
    request: Request,
    actor_email: str | None = None,
    action_type: str | None = None,
    audit_id_context: str | None = None,
    record_id: str | None = None,
    from_date: date | None = None,
    to_date: date | None = None,
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    stmt = _apply_filters(
        select(AuditLog), actor_email, action_type, audit_id_context, record_id, from_date, to_date
    )
    rows = (await session.execute(stmt.order_by(AuditLog.timestamp_utc.desc()).limit(5000))).scalars().all()
    buf = StringIO()
    writer = csv.writer(buf)
    writer.writerow([
        "display_id", "timestamp_ist", "actor_email", "actor_role",
        "audit_id_context", "module_name", "record_id", "action_type",
        "ip_address", "old_value_json", "new_value_json",
    ])
    for r in rows:
        writer.writerow([
            _csv_safe(r.display_id),
            _csv_safe(format_ist(r.timestamp_utc)),
            _csv_safe(r.actor_email),
            _csv_safe(r.actor_role),
            _csv_safe(r.audit_id_context),
            _csv_safe(r.module_name),
            _csv_safe(r.record_id),
            _csv_safe(r.action_type),
            _csv_safe(r.ip_address),
            _csv_safe(r.old_value_json),
            _csv_safe(r.new_value_json),
        ])
    csv_payload = buf.getvalue()
    await write_audit_log(
        session,
        actor_email=principal.email,
        actor_role=principal.role,
        module_name="LOG",
        action_type="EXPORT",
        record_id="AUDIT_LOGS_CSV",
        new_value_json={"row_count": len(rows)},
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )
    await session.commit()
    return StreamingResponse(
        iter([csv_payload]),
        media_type="text/csv",
        headers={
            "Content-Disposition": 'attachment; filename="audit_logs.csv"',
            "X-Export-Truncated": "true" if len(rows) >= 5000 else "false",
        },
    )


@router.get("/verify-chain")
async def verify_audit_log_chain(
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    """Cryptographically verify SHA-256 hash chaining across chained audit_logs rows."""
    from sqlalchemy import text

    from app.core.audit_logger import compute_log_row_hash

    rows = (
        await session.execute(
            text(
                "SELECT display_id, timestamp_utc, actor_email, actor_role, module_name, "
                "audit_id_context, record_id, action_type, old_value_json, new_value_json, "
                "ip_address, prev_row_hash, row_hash_sha256 "
                "FROM audit_logs WHERE row_hash_sha256 IS NOT NULL "
                "ORDER BY timestamp_utc ASC, id ASC LIMIT 10000"
            )
        )
    ).mappings().all()

    import hashlib
    import json

    checked = 0
    legacy_v1_rows = 0
    broken: list[str] = []
    for r in rows:
        checked += 1
        prev_h = r["prev_row_hash"] or ("0" * 64)
        ts_iso = r["timestamp_utc"].isoformat()
        ip_str = str(r["ip_address"]) if r["ip_address"] else None
        expected_v2 = compute_log_row_hash(
            prev_hash=prev_h,
            display_id=r["display_id"],
            timestamp_iso=ts_iso,
            actor_email=r["actor_email"],
            actor_role=r["actor_role"] or "",
            module_name=r["module_name"] or "",
            audit_id_context=r["audit_id_context"],
            record_id=r["record_id"],
            action_type=r["action_type"],
            old_value_json=r["old_value_json"],
            new_value_json=r["new_value_json"],
            ip_address=ip_str,
        )
        if expected_v2 == r["row_hash_sha256"]:
            continue
        # Backward-compatible check for pre-upgrade historical WORM rows (v1 preimage)
        v1_payload = "|".join([
            prev_h,
            r["display_id"],
            ts_iso,
            r["actor_email"],
            r["record_id"] or "",
            r["action_type"],
            json.dumps(r["new_value_json"] or {}, sort_keys=True, default=str),
        ])
        expected_v1 = hashlib.sha256(v1_payload.encode("utf-8")).hexdigest()
        if expected_v1 == r["row_hash_sha256"]:
            legacy_v1_rows += 1
            continue
        broken.append(r["display_id"])
        if len(broken) >= 10:
            break

    return {
        "ok": len(broken) == 0,
        "checked_rows": checked,
        "legacy_v1_verified": legacy_v1_rows,
        "broken_display_ids": broken,
        "status": "INTACT" if not broken else "TAMPER_DETECTED",
    }
