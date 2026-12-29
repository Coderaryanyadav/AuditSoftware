"""Service layer for RBIA Planning, Overview KPIs, and ERA computations."""
from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.foundation import AuditLog, User
from app.models.rbia import Audit, AuditEntity, CustomFieldDefinition, Observation


async def get_hub_overview(session: AsyncSession) -> dict[str, int]:
    """Return live PostgreSQL KPI counts for the main dashboard overview."""
    active_users = (
        await session.execute(select(func.count(User.id)).where(User.is_active.is_(True)))
    ).scalar_one()
    log_count = (await session.execute(select(func.count(AuditLog.id)))).scalar_one()
    blocked_count = (
        await session.execute(
            select(func.count(AuditLog.id)).where(
                AuditLog.action_type.in_(["LOGIN_FAIL", "ACCESS_BLOCKED"])
            )
        )
    ).scalar_one()
    custom_fields = (
        await session.execute(
            select(func.count(CustomFieldDefinition.id)).where(CustomFieldDefinition.is_active.is_(True))
        )
    ).scalar_one()
    entities = (await session.execute(select(func.count(AuditEntity.id)))).scalar_one()
    audits = (await session.execute(select(func.count(Audit.id)))).scalar_one()
    open_obs = (
        await session.execute(
            select(func.count(Observation.id)).where(Observation.status != "VERIFIED_CLOSED")
        )
    ).scalar_one()
    return {
        "active_tier1_users": active_users,
        "immutable_log_events": log_count,
        "blocked_access_events": blocked_count,
        "custom_fields_active": custom_fields,
        "auditable_entities": entities,
        "audit_engagements": audits,
        "open_observations": open_obs,
    }
