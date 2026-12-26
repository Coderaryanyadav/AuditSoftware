from __future__ import annotations

import re

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import Principal, require_audit_function
from app.core.database import get_db
from app.core.time_utils import utc_now
from app.models.rbia import Audit, AuditEntity, EntityRiskAssessment, Observation, RbiaMethodology

router = APIRouter(tags=["search"])


def normalize_smart_query(raw: str) -> tuple[str | None, str]:
    """Resolves 'OBS 14' -> ('OBS', 'OBS-2026-000000014') or '14' -> (None, '-000000014')."""
    text = raw.strip().upper()
    m = re.match(r"^([A-Z]{3})\s+(\d+)$", text)
    if m:
        prefix, num = m.group(1), int(m.group(2))
        return prefix, f"{prefix}-{utc_now().year}-{num:09d}"
    if text.isdigit():
        return None, f"{int(text):09d}"
    return None, text


@router.get("/search")
async def smart_search(
    q: str = Query(min_length=1, max_length=64),
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    prefix, normalized = normalize_smart_query(q)
    results: list[dict] = []
    targets = [
        ("ENT", AuditEntity, AuditEntity.entity_name),
        ("MTH", RbiaMethodology, RbiaMethodology.name),
        ("ERA", EntityRiskAssessment, EntityRiskAssessment.financial_year),
        ("AUD", Audit, Audit.audit_title),
        ("OBS", Observation, Observation.title),
    ]
    for mod, model, label_col in targets:
        if prefix and prefix != mod:
            continue
        rows = (
            await session.execute(
                select(model.display_id, label_col)
                .where(model.display_id.ilike(f"%{normalized}%") | label_col.ilike(f"%{q.strip()}%"))
                .limit(10)
            )
        ).all()
        for did, label in rows:
            results.append({"module": mod, "display_id": did, "label": str(label)})
    return {"query": q, "normalized": normalized, "results": results}
