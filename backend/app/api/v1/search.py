from __future__ import annotations

import re

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import Principal, require_audit_function
from app.core.database import get_db
from app.models.foundation import AuditLog, User
from app.models.modules import (
    AuditChecklist,
    AuditIndent,
    MasterCause,
    MasterControl,
    MasterRisk,
    ObservationRca,
    RegulatoryIngestion,
    StandardClause,
)
from app.models.rbia import (
    ActionPlan,
    AnnualAuditPlan,
    Audit,
    AuditEntity,
    EntityRiskAssessment,
    Observation,
    RbiaMethodology,
)
from app.models.v21 import BlockerShift, KickoffNomination, KraScorecard

router = APIRouter(tags=["search"])


def _escape_like(value: str) -> str:
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def normalize_smart_query(raw: str) -> tuple[str | None, str]:
    """Resolves 'OBS 14' or 'OBS-14' -> ('OBS', '-000000014') across ALL years, or '14' -> (None, '000000014')."""
    text = raw.strip().upper()
    m = re.match(r"^([A-Z]{3})[\s\-]+(\d+)$", text)
    if m:
        prefix, num = m.group(1), int(m.group(2))
        return prefix, f"-{num:09d}"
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
    safe_norm = _escape_like(normalized)
    safe_q = _escape_like(q.strip())
    results: list[dict] = []
    targets = [
        ("ENT", AuditEntity, AuditEntity.entity_name),
        ("MTH", RbiaMethodology, RbiaMethodology.name),
        ("ERA", EntityRiskAssessment, EntityRiskAssessment.financial_year),
        ("PLN", AnnualAuditPlan, AnnualAuditPlan.financial_year),
        ("AUD", Audit, Audit.audit_title),
        ("OBS", Observation, Observation.title),
        ("ACT", ActionPlan, ActionPlan.action_description),
        ("CAU", MasterCause, MasterCause.title),
        ("RSK", MasterRisk, MasterRisk.risk_statement),
        ("CTR", MasterControl, MasterControl.control_title),
        ("IND", AuditIndent, AuditIndent.title),
        ("CHK", AuditChecklist, AuditChecklist.step_title),
        ("STD", StandardClause, StandardClause.clause_title),
        ("ING", RegulatoryIngestion, RegulatoryIngestion.framework_name),
        ("RCA", ObservationRca, ObservationRca.root_cause_summary),
        ("USR", User, User.email),
        ("KNF", KickoffNomination, KickoffNomination.spoc_email),
        ("BLK", BlockerShift, BlockerShift.blocker_reason),
        ("KRA", KraScorecard, KraScorecard.owner_email),
        ("LOG", AuditLog, AuditLog.actor_email),
    ]
    for mod, model, label_col in targets:
        if prefix and prefix != mod:
            continue
        rows = (
            await session.execute(
                select(model.display_id, label_col)
                .where(
                    model.display_id.ilike(f"%{safe_norm}%", escape="\\")
                    | label_col.ilike(f"%{safe_q}%", escape="\\")
                )
                .limit(10)
            )
        ).all()
        for did, label in rows:
            results.append({"module": mod, "display_id": did, "label": str(label)})
    return {"query": q, "normalized": normalized, "results": results}
