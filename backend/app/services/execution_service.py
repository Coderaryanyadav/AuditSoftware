"""Service layer for Audit Execution engagements and workpaper queries."""
from __future__ import annotations

from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.rbia import Audit, AuditEntity


async def list_audit_engagements(session: AsyncSession) -> list[dict[str, Any]]:
    """Return all audit engagements enriched with entity names."""
    audits = (await session.execute(select(Audit).order_by(Audit.id.desc()))).scalars().all()
    entities = {
        e.id: e.entity_name
        for e in (await session.execute(select(AuditEntity))).scalars().all()
    }
    return [
        {
            "id": a.id,
            "display_id": a.display_id,
            "entity_id": a.entity_id,
            "entity_name": entities.get(a.entity_id, ""),
            "audit_title": a.audit_title,
            "composite_risk_rating": a.composite_risk_rating,
            "mandatory_100_pct_testing": a.mandatory_100_pct_testing,
            "audit_spoc_email": a.audit_spoc_email,
            "status": a.status,
            "control_health_score": (
                str(a.control_health_score) if a.control_health_score is not None else None
            ),
            "report_rating": a.report_rating,
        }
        for a in audits
    ]
