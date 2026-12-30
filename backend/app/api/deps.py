from dataclasses import dataclass
from datetime import timedelta

from fastapi import Depends, HTTPException, Request, Response, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.database import get_db
from app.core.policy import policy_int
from app.core.security import sha256_hex
from app.core.time_utils import utc_now
from app.models.foundation import AuthSession, DomainWhitelist, User

settings = get_settings()


@dataclass(frozen=True)
class Principal:
    session_id: int
    session_tier: str
    email: str
    role: str
    is_audit_function: bool
    scoped_target_module: str | None
    scoped_target_record_id: str | None
    expires_at_utc: str


async def get_current_principal(
    request: Request,
    response: Response,
    session: AsyncSession = Depends(get_db),
) -> Principal:
    raw = request.cookies.get(settings.session_cookie_name)
    if not raw:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required.")
    sess = (await session.execute(select(AuthSession).where(AuthSession.token_hash == sha256_hex(raw)))).scalar_one_or_none()
    now = utc_now()
    if not sess or sess.is_revoked or sess.expires_at_utc < now:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session expired or revoked.")
    if sess.session_tier == "PORTAL":
        if sess.user_id is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid portal session.")
        user_row = (
            await session.execute(
                select(User.is_active, User.role, User.is_audit_function).where(User.id == sess.user_id)
            )
        ).one_or_none()
        if not user_row or not user_row[0]:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User account has been deactivated.")
        sess.actor_role = user_row[1]
        sess.is_audit_function = user_row[2]
    email_domain = sess.actor_email.split("@")[-1].strip().lower()
    if not (
        await session.execute(select(DomainWhitelist.id).where(DomainWhitelist.domain == email_domain))
    ).scalar_one_or_none():
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Email domain is no longer whitelisted.")
    # Throttle sliding-session DB writes to avoid write locks on rapid read-only GETs
    if request.method != "GET" or (now - sess.last_activity_utc).total_seconds() >= 60:
        sess.last_activity_utc = now
        if sess.session_tier == "AUDITEE_SCOPED":
            ttl = settings.magic_session_ttl_minutes
        else:
            ttl = await policy_int(session, "session_timeout_minutes", settings.session_timeout_minutes)
        sess.expires_at_utc = now + timedelta(minutes=ttl)
        await session.commit()
        request.state.refresh_cookie = (raw, ttl * 60)
        from app.core.security import set_session_cookie
        set_session_cookie(response, raw, ttl * 60)
    return Principal(
        session_id=sess.id,
        session_tier=sess.session_tier,
        email=sess.actor_email,
        role=sess.actor_role,
        is_audit_function=sess.is_audit_function,
        scoped_target_module=sess.scoped_target_module,
        scoped_target_record_id=sess.scoped_target_record_id,
        expires_at_utc=sess.expires_at_utc.isoformat(),
    )


async def require_audit_function(
    request: Request,
    principal: Principal = Depends(get_current_principal),
) -> Principal:
    if principal.session_tier != "PORTAL" or not principal.is_audit_function:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Functional Chinese Wall: is_audit_function=TRUE required.")
    if principal.role == "ACB_Board_ReadOnly" and request.method != "GET":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="ACB_Board_ReadOnly is restricted to GET requests.")
    return principal


async def require_admin_or_audit_function(
    request: Request,
    principal: Principal = Depends(get_current_principal),
) -> Principal:
    """Allows HIA_CAE (audit function) or Sys_Admin (IT admin) on admin/ops routes without weakening Chinese Wall on audit data."""
    if principal.session_tier != "PORTAL":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Portal session required.")
    if principal.role == "Sys_Admin":
        return principal
    if not principal.is_audit_function:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Functional Chinese Wall: is_audit_function=TRUE required.")
    if principal.role == "ACB_Board_ReadOnly" and request.method != "GET":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="ACB_Board_ReadOnly is restricted to GET requests.")
    return principal
