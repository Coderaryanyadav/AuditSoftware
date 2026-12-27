from __future__ import annotations

import ipaddress

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.ids import generate_display_id
from app.core.time_utils import utc_now
from app.models.foundation import AuditLog


def _safe_inet(ip_address: str | None) -> str | None:
    if not ip_address:
        return None
    try:
        return str(ipaddress.ip_address(ip_address.strip()))
    except ValueError:
        return None


async def write_audit_log(
    session: AsyncSession,
    *,
    actor_email: str,
    actor_role: str,
    module_name: str,
    action_type: str,
    record_id: str | None = None,
    audit_id_context: str | None = None,
    old_value_json: dict | None = None,
    new_value_json: dict | None = None,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> str:
    """Append an immutable LOG-YYYY-000000001 record inside the caller's transaction."""
    ts = utc_now()
    display_id = await generate_display_id(session, "LOG", year=ts.year)
    session.add(
        AuditLog(
            display_id=display_id,
            timestamp_utc=ts,
            actor_email=actor_email,
            actor_role=actor_role,
            audit_id_context=audit_id_context,
            module_name=module_name,
            record_id=record_id,
            action_type=action_type,
            old_value_json=old_value_json,
            new_value_json=new_value_json,
            ip_address=_safe_inet(ip_address),
            user_agent=user_agent,
        )
    )
    return display_id
