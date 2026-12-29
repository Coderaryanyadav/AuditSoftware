"""Service layer for Master Libraries (CAU/RSK/CTR/IND/CHK) queries."""
from __future__ import annotations

from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.modules import (
    MasterCause,
    MasterChecklistTemplate,
    MasterControl,
    MasterIndentTemplate,
    MasterRisk,
)


def _escape_like(raw: str) -> str:
    return raw.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


async def list_master_universes(
    session: AsyncSession,
    *,
    q: str | None = None,
    domain: str | None = None,
    limit: int = 200,
    offset: int = 0,
) -> dict[str, Any]:
    """Query all 5 master libraries with optional domain [A-Z] and text search filters."""
    cau_stmt = select(MasterCause)
    rsk_stmt = select(MasterRisk)
    ctr_stmt = select(MasterControl)
    ind_stmt = select(MasterIndentTemplate)
    chk_stmt = select(MasterChecklistTemplate)

    if domain:
        prefix = f"[{domain}]%"
        cau_stmt = cau_stmt.where(MasterCause.title.like(prefix))
        rsk_stmt = rsk_stmt.where(MasterRisk.risk_event.like(prefix))
        ctr_stmt = ctr_stmt.where(MasterControl.control_title.like(prefix))
        ind_stmt = ind_stmt.where(MasterIndentTemplate.title.like(prefix))
        chk_stmt = chk_stmt.where(
            MasterChecklistTemplate.test_procedure.ilike(f"%[{domain}]%", escape="\\")
            | MasterChecklistTemplate.step_title.ilike(f"%{domain}%", escape="\\")
        )

    if q and q.strip():
        pat = f"%{_escape_like(q)}%"
        cau_stmt = cau_stmt.where(
            MasterCause.title.ilike(pat, escape="\\") | MasterCause.display_id.ilike(pat, escape="\\")
        )
        rsk_stmt = rsk_stmt.where(
            MasterRisk.risk_statement.ilike(pat, escape="\\") | MasterRisk.display_id.ilike(pat, escape="\\")
        )
        ctr_stmt = ctr_stmt.where(
            MasterControl.control_title.ilike(pat, escape="\\") | MasterControl.display_id.ilike(pat, escape="\\")
        )
        ind_stmt = ind_stmt.where(
            MasterIndentTemplate.title.ilike(pat, escape="\\") | MasterIndentTemplate.display_id.ilike(pat, escape="\\")
        )
        chk_stmt = chk_stmt.where(
            MasterChecklistTemplate.step_title.ilike(pat, escape="\\")
            | MasterChecklistTemplate.display_id.ilike(pat, escape="\\")
        )

    counts = {
        "causes": (await session.execute(select(func.count(MasterCause.id)))).scalar_one(),
        "risks": (await session.execute(select(func.count(MasterRisk.id)))).scalar_one(),
        "controls": (await session.execute(select(func.count(MasterControl.id)))).scalar_one(),
        "indent_templates": (await session.execute(select(func.count(MasterIndentTemplate.id)))).scalar_one(),
        "checklist_templates": (await session.execute(select(func.count(MasterChecklistTemplate.id)))).scalar_one(),
    }
    filtered_counts = {
        "causes": (await session.execute(select(func.count()).select_from(cau_stmt.subquery()))).scalar_one(),
        "risks": (await session.execute(select(func.count()).select_from(rsk_stmt.subquery()))).scalar_one(),
        "controls": (await session.execute(select(func.count()).select_from(ctr_stmt.subquery()))).scalar_one(),
        "indent_templates": (await session.execute(select(func.count()).select_from(ind_stmt.subquery()))).scalar_one(),
        "checklist_templates": (await session.execute(select(func.count()).select_from(chk_stmt.subquery()))).scalar_one(),
    }

    causes = (await session.execute(cau_stmt.order_by(MasterCause.id.desc()).offset(offset).limit(limit))).scalars().all()
    risks = (await session.execute(rsk_stmt.order_by(MasterRisk.id.desc()).offset(offset).limit(limit))).scalars().all()
    controls = (await session.execute(ctr_stmt.order_by(MasterControl.id.desc()).offset(offset).limit(limit))).scalars().all()
    ind_tpls = (await session.execute(ind_stmt.order_by(MasterIndentTemplate.id.desc()).offset(offset).limit(limit))).scalars().all()
    chk_tpls = (await session.execute(chk_stmt.order_by(MasterChecklistTemplate.id.desc()).offset(offset).limit(limit))).scalars().all()
    return {
        "counts": counts,
        "filtered_counts": filtered_counts,
        "causes": [{"id": c.id, "display_id": c.display_id, "title": c.title, "category": c.category, "status": c.status} for c in causes],
        "risks": [{"id": r.id, "display_id": r.display_id, "risk_event": r.risk_event, "potential_consequence": r.potential_consequence, "risk_statement": r.risk_statement, "cause_id": r.cause_id} for r in risks],
        "controls": [{"id": c.id, "display_id": c.display_id, "control_title": c.control_title, "control_type": c.control_type, "automation_level": c.automation_level, "cause_id": c.cause_id, "risk_id": c.risk_id} for c in controls],
        "indent_templates": [{"id": i.id, "display_id": i.display_id, "title": i.title, "request_description": i.request_description, "control_id": i.control_id} for i in ind_tpls],
        "checklist_templates": [{"id": c.id, "display_id": c.display_id, "step_title": c.step_title, "test_type": c.test_type, "control_id": c.control_id} for c in chk_tpls],
    }
