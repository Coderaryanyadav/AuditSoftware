"""Automation endpoints: monthly WORM partition rollover, 36m ceiling alerts, overdue escalations, bulk IND dispatch."""
from __future__ import annotations

from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import Principal, require_admin_or_audit_function, require_audit_function
from app.core.audit_logger import write_audit_log
from app.core.config import get_settings
from app.core.database import get_db
from app.core.email_service import send_smtp_email
from app.core.security import generate_opaque_token, sha256_hex
from app.core.time_utils import ist_today, utc_now
from app.models.foundation import MagicLink
from app.models.modules import AuditIndent
from app.models.rbia import Audit, AuditEntity, Observation

settings = get_settings()

router = APIRouter(prefix="/automation", tags=["automation"])


def _month_add(year: int, month: int, offset: int) -> tuple[int, int]:
    total = (year * 12 + (month - 1)) + offset
    return total // 12, (total % 12) + 1


@router.post("/ensure-partitions")
async def ensure_audit_log_partitions(
    months_ahead: int = 12,
    principal: Principal = Depends(require_admin_or_audit_function),
    session: AsyncSession = Depends(get_db),
):
    """Idempotently create the next N monthly RANGE (timestamp_utc) partitions for audit_logs."""
    if principal.role not in ("HIA_CAE", "Sys_Admin"):
        raise HTTPException(status_code=403, detail="Only HIA_CAE or Sys_Admin may manage partitions.")
    now = utc_now()
    created: list[str] = []
    for i in range(max(1, min(months_ahead, 24))):
        y1, m1 = _month_add(now.year, now.month, i)
        y2, m2 = _month_add(now.year, now.month, i + 1)
        part_name = f"audit_logs_{y1}_{m1:02d}"
        sql = (
            f"CREATE TABLE IF NOT EXISTS {part_name} PARTITION OF audit_logs "
            f"FOR VALUES FROM ('{y1}-{m1:02d}-01 00:00:00+00') TO ('{y2}-{m2:02d}-01 00:00:00+00');"
        )
        await session.execute(text(sql))
        created.append(part_name)
    await session.commit()
    return {"ok": True, "ensured_partitions": created}


@router.get("/ceiling-alerts")
async def get_36_month_ceiling_alerts(
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    """Flag entities approaching or breaching the 36-month RBI Para 51J(3) regulatory ceiling."""
    today = ist_today()
    entities = (await session.execute(select(AuditEntity))).scalars().all()
    alerts: list[dict] = []
    for e in entities:
        if e.last_closed_audit_date is None:
            alerts.append({"display_id": e.display_id, "entity_name": e.entity_name, "months_elapsed": None, "level": "DAY1_UNAUDITED"})
            continue
        months = round((today - e.last_closed_audit_date).days / 30.4375)
        if months >= 36:
            level = "BREACH_36M"
        elif months >= 33:
            level = "WARN_33M"
        elif months >= 30:
            level = "WATCH_30M"
        else:
            continue
        alerts.append({"display_id": e.display_id, "entity_name": e.entity_name, "months_elapsed": months, "level": level})
    return {"count": len(alerts), "alerts": alerts}


@router.get("/overdue-escalations")
async def get_overdue_escalations(
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    """Group open OBS by overdue bucket and flag extension_count >= 2 for ACB watchlist."""
    today = ist_today()
    obs_rows = (await session.execute(select(Observation).where(Observation.status != "VERIFIED_CLOSED"))).scalars().all()
    overdue: list[dict] = []
    ext_abuse: list[dict] = []
    for o in obs_rows:
        if o.extension_count >= 2:
            ext_abuse.append({"display_id": o.display_id, "title": o.title, "extension_count": o.extension_count, "owner": o.observation_owner_email})
        if o.due_date and o.due_date < today:
            days = (today - o.due_date).days
            bucket = "0-30 Days" if days <= 30 else ("31-60 Days" if days <= 60 else ">60 Days")
            overdue.append({"display_id": o.display_id, "title": o.title, "severity": o.severity, "days_overdue": days, "bucket": bucket, "owner": o.observation_owner_email})
    return {"overdue_count": len(overdue), "overdue": overdue, "extension_abuse_count": len(ext_abuse), "extension_abuse": ext_abuse}


@router.post("/audits/{audit_id}/bulk-dispatch-indents")
async def bulk_dispatch_indents(
    audit_id: int,
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    """Generate & email Scoped Magic Links for every OPEN indent inside an audit in one click."""
    aud = (await session.execute(select(Audit).where(Audit.id == audit_id))).scalar_one_or_none()
    if not aud:
        raise HTTPException(status_code=404, detail="Audit not found.")
    if aud.status == "FINALIZED":
        raise HTTPException(status_code=409, detail="Cannot dispatch upload links on a FINALIZED audit.")
    indents = (
        await session.execute(select(AuditIndent).where(AuditIndent.audit_id == audit_id, AuditIndent.status == "OPEN"))
    ).scalars().all()
    dispatched: list[dict] = []
    expires_at = utc_now() + timedelta(days=7)
    pending_emails: list[tuple[str, str, str, str]] = []
    for ind in indents:
        prior_links = (
            await session.execute(
                select(MagicLink).where(
                    MagicLink.target_module == "IND",
                    MagicLink.target_record_id == ind.display_id,
                    MagicLink.is_revoked.is_(False),
                )
            )
        ).scalars().all()
        for pl in prior_links:
            pl.is_revoked = True
        raw_token = generate_opaque_token()
        session.add(
            MagicLink(
                token_hash=sha256_hex(raw_token),
                auditee_email=ind.spoc_email,
                target_module="IND",
                target_record_id=ind.display_id,
                allowed_actions={"upload_evidence": True},
                expires_at=expires_at,
                issued_by_email=principal.email,
            )
        )
        link_url = f"{settings.frontend_origin.rstrip('/')}/magic/{raw_token}"
        pending_emails.append((ind.display_id, ind.title, ind.spoc_email, link_url))
        await write_audit_log(
            session,
            actor_email=principal.email,
            actor_role=principal.role,
            module_name="IND",
            action_type="DISPATCH",
            record_id=ind.display_id,
            audit_id_context=aud.display_id,
            new_value_json={"spoc_email": ind.spoc_email},
        )
    await session.commit()
    for did, title, spoc_email, link_url in pending_emails:
        await send_smtp_email(
            recipient=spoc_email,
            subject=f"PRAMAAN — Audit Evidence Request ({did})",
            body_text=f"Please submit evidence for {did} ({title}) via:\n{link_url}\n",
        )
        dispatched.append({"indent_display_id": did, "spoc_email": spoc_email, "emailed": True})
    return {"dispatched_count": len(dispatched), "links": dispatched}
