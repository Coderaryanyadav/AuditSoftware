from __future__ import annotations

import hashlib
import ipaddress
import json

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.ids import generate_display_id
from app.core.time_utils import utc_now
from app.models.foundation import AuditLog

GENESIS_HASH = "0" * 64


def _safe_inet(ip_address: str | None) -> str | None:
    if not ip_address:
        return None
    try:
        return str(ipaddress.ip_address(ip_address.strip()))
    except ValueError:
        return None


def compute_log_row_hash(
    *,
    prev_hash: str,
    display_id: str,
    timestamp_iso: str,
    actor_email: str,
    actor_role: str = "",
    module_name: str = "",
    audit_id_context: str | None = None,
    record_id: str | None,
    action_type: str,
    old_value_json: dict | None = None,
    new_value_json: dict | None,
    ip_address: str | None = None,
) -> str:
    payload = "|".join([
        prev_hash or GENESIS_HASH,
        display_id,
        timestamp_iso,
        actor_email,
        actor_role,
        module_name,
        audit_id_context or "",
        record_id or "",
        action_type,
        json.dumps(old_value_json or {}, sort_keys=True, default=str),
        json.dumps(new_value_json or {}, sort_keys=True, default=str),
        ip_address or "",
    ])
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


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
    """Append an immutable, serialized SHA-256 hash-chained LOG-YYYY-000000001 record inside the caller's transaction."""
    # Serialize hash-chain head reads to prevent concurrent chain forks
    await session.execute(text("SELECT pg_advisory_xact_lock(724090)"))
    ts = utc_now()
    safe_ip = _safe_inet(ip_address)
    display_id = await generate_display_id(session, "LOG", year=ts.year)
    prev_hash = (
        await session.execute(
            text("SELECT row_hash_sha256 FROM audit_logs WHERE row_hash_sha256 IS NOT NULL ORDER BY timestamp_utc DESC, id DESC LIMIT 1")
        )
    ).scalar_one_or_none() or GENESIS_HASH
    row_hash = compute_log_row_hash(
        prev_hash=prev_hash,
        display_id=display_id,
        timestamp_iso=ts.isoformat(),
        actor_email=actor_email,
        actor_role=actor_role,
        module_name=module_name,
        audit_id_context=audit_id_context,
        record_id=record_id,
        action_type=action_type,
        old_value_json=old_value_json,
        new_value_json=new_value_json,
        ip_address=safe_ip,
    )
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
            ip_address=safe_ip,
            user_agent=user_agent,
            prev_row_hash=prev_hash,
            row_hash_sha256=row_hash,
        )
    )
    return display_id
