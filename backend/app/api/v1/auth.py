from datetime import timedelta
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import Principal, get_current_principal
from app.core.audit_logger import write_audit_log
from app.core.config import get_settings
from app.core.database import get_db
from app.core.email_service import send_smtp_email
from app.core.security import (
    check_otp_rate_limit,
    clear_session_cookie,
    constant_time_equal,
    generate_opaque_token,
    generate_otp_code,
    hash_otp,
    set_session_cookie,
    sha256_hex,
)
from app.core.time_utils import format_ist, utc_now
from app.models.foundation import AuthSession, DomainWhitelist, MagicLink, OtpChallenge, User

router = APIRouter(prefix="/auth", tags=["auth"])
settings = get_settings()


class RequestOtpIn(BaseModel):
    email: EmailStr


class VerifyOtpIn(BaseModel):
    email: EmailStr
    otp: str = Field(min_length=6, max_length=6, pattern=r"^\d{6}$")


class MagicVerifyOtpIn(BaseModel):
    otp: str = Field(min_length=6, max_length=6, pattern=r"^\d{6}$")


@router.post("/request-otp")
async def request_otp(payload: RequestOtpIn, request: Request, session: AsyncSession = Depends(get_db)):
    email = payload.email.strip().lower()
    ip = request.client.host if request.client else "unknown"
    if not check_otp_rate_limit(f"{email}:{ip}"):
        raise HTTPException(status_code=429, detail="Rate limit exceeded: max 3 OTP requests per 15 minutes.")

    user = (await session.execute(select(User).where(User.email == email, User.is_active.is_(True)))).scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=403, detail="Email is not whitelisted or active.")

    domain = email.split("@")[-1]
    dom = (await session.execute(select(DomainWhitelist).where(DomainWhitelist.domain == domain))).scalar_one_or_none()
    if not dom:
        raise HTTPException(status_code=403, detail="Email domain is not whitelisted.")

    otp = generate_otp_code()
    expires_at = utc_now() + timedelta(minutes=settings.otp_ttl_minutes)
    session.add(
        OtpChallenge(
            email=email,
            purpose="PORTAL_LOGIN",
            otp_hash=hash_otp(email, otp, "PORTAL_LOGIN"),
            expires_at_utc=expires_at,
            request_ip=ip,
        )
    )
    await session.commit()

    await send_smtp_email(
        recipient=email,
        subject="SFB RBIA — 6-Digit Login OTP",
        body_text=f"Your verification code is {otp}. Expires in {settings.otp_ttl_minutes} minutes.",
    )
    return {"ok": True, "expires_at_ist": format_ist(expires_at)}


@router.post("/verify-otp")
async def verify_otp(payload: VerifyOtpIn, request: Request, response: Response, session: AsyncSession = Depends(get_db)):
    email = payload.email.strip().lower()
    user = (await session.execute(select(User).where(User.email == email, User.is_active.is_(True)))).scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=403, detail="User not active.")

    ch = (
        await session.execute(
            select(OtpChallenge)
            .where(OtpChallenge.email == email, OtpChallenge.purpose == "PORTAL_LOGIN", OtpChallenge.consumed_at_utc.is_(None))
            .order_by(OtpChallenge.id.desc())
            .limit(1)
        )
    ).scalar_one_or_none()

    now = utc_now()
    if not ch or ch.expires_at_utc < now or ch.attempts >= ch.max_attempts:
        raise HTTPException(status_code=401, detail="OTP invalid, expired, or locked.")

    if not constant_time_equal(hash_otp(email, payload.otp, "PORTAL_LOGIN"), ch.otp_hash):
        ch.attempts += 1
        if ch.attempts >= ch.max_attempts:
            ch.consumed_at_utc = now
        await session.commit()
        raise HTTPException(status_code=401, detail="Invalid OTP.")

    ch.consumed_at_utc = now
    raw_token = generate_opaque_token()
    expires_at = now + timedelta(minutes=settings.session_timeout_minutes)
    session.add(
        AuthSession(
            token_hash=sha256_hex(raw_token),
            session_tier="PORTAL",
            user_id=user.id,
            actor_email=user.email,
            actor_role=user.role,
            is_audit_function=user.is_audit_function,
            ip_address=request.client.host if request.client else None,
            user_agent=request.headers.get("user-agent"),
            last_activity_utc=now,
            expires_at_utc=expires_at,
        )
    )
    await session.commit()
    set_session_cookie(response, raw_token, settings.session_timeout_minutes * 60)
    return {"ok": True, "role": user.role, "email": user.email, "expires_at_utc": expires_at.isoformat()}


@router.get("/me")
async def me(principal: Principal = Depends(get_current_principal)):
    return {
        "session_tier": principal.session_tier,
        "email": principal.email,
        "role": principal.role,
        "is_audit_function": principal.is_audit_function,
        "expires_at_utc": principal.expires_at_utc,
    }


@router.post("/logout")
async def logout(
    request: Request,
    response: Response,
    session: AsyncSession = Depends(get_db),
):
    raw_token = request.cookies.get(settings.session_cookie_name)
    if raw_token:
        sess = (
            await session.execute(
                select(AuthSession).where(AuthSession.token_hash == sha256_hex(raw_token))
            )
        ).scalar_one_or_none()
        if sess and not sess.is_revoked:
            sess.is_revoked = True
            await write_audit_log(
                session,
                actor_email=sess.actor_email,
                actor_role=sess.actor_role,
                module_name="USR",
                action_type="LOGOUT",
                record_id=sess.actor_email,
                ip_address=request.client.host if request.client else None,
                user_agent=request.headers.get("user-agent"),
            )
            await session.commit()
    clear_session_cookie(response)
    return {"ok": True, "session_revoked": bool(raw_token)}


@router.get("/magic/{token}")
async def magic_neutral_landing(token: str, session: AsyncSession = Depends(get_db)):
    """Email-Bot Safe: GET NEVER consumes the token or issues a session."""
    link = (await session.execute(select(MagicLink).where(MagicLink.token_hash == sha256_hex(token)))).scalar_one_or_none()
    if not link or link.is_revoked or link.expires_at < utc_now():
        raise HTTPException(status_code=410, detail="Magic link invalid or expired.")
    return {
        "valid": True,
        "target_module": link.target_module,
        "target_record_id": link.target_record_id,
        "message": "Verify Identity to Access Audit Item",
    }


@router.post("/magic/{token}/request-otp")
async def magic_request_otp(token: str, request: Request, session: AsyncSession = Depends(get_db)):
    """Triggered explicitly by the human clicking 'Send 6-Digit OTP' on the neutral landing page."""
    token_hash = sha256_hex(token)
    link = (await session.execute(select(MagicLink).where(MagicLink.token_hash == token_hash))).scalar_one_or_none()
    if not link or link.is_revoked or link.expires_at < utc_now():
        raise HTTPException(status_code=410, detail="Magic link invalid or expired.")
    ip = request.client.host if request.client else "unknown"
    if not check_otp_rate_limit(f"magic:{link.auditee_email}:{ip}"):
        raise HTTPException(status_code=429, detail="Rate limit exceeded: max 3 OTP requests per 15 minutes.")
    otp = generate_otp_code()
    expires_at = utc_now() + timedelta(minutes=settings.otp_ttl_minutes)
    session.add(
        OtpChallenge(
            email=link.auditee_email,
            purpose="MAGIC_LINK",
            magic_link_token_hash=token_hash,
            otp_hash=hash_otp(link.auditee_email, otp, "MAGIC_LINK", token_hash),
            expires_at_utc=expires_at,
            request_ip=ip,
        )
    )
    await session.commit()
    await send_smtp_email(
        recipient=link.auditee_email,
        subject=f"SFB RBIA — Verification OTP for {link.target_record_id}",
        body_text=f"Your verification code for {link.target_record_id} is {otp}. Expires in {settings.otp_ttl_minutes} minutes.",
    )
    return {"ok": True, "expires_at_ist": format_ist(expires_at)}


@router.post("/magic/{token}/verify-otp")
async def magic_verify_otp(token: str, payload: MagicVerifyOtpIn, response: Response, session: AsyncSession = Depends(get_db)):
    token_hash = sha256_hex(token)
    link = (await session.execute(select(MagicLink).where(MagicLink.token_hash == token_hash))).scalar_one_or_none()
    if not link or link.is_revoked or link.expires_at < utc_now():
        raise HTTPException(status_code=410, detail="Magic link invalid or expired.")
    ch = (
        await session.execute(
            select(OtpChallenge)
            .where(OtpChallenge.email == link.auditee_email, OtpChallenge.magic_link_token_hash == token_hash, OtpChallenge.consumed_at_utc.is_(None))
            .order_by(OtpChallenge.id.desc())
            .limit(1)
        )
    ).scalar_one_or_none()
    now = utc_now()
    if not ch or ch.expires_at_utc < now or ch.attempts >= ch.max_attempts:
        raise HTTPException(status_code=401, detail="OTP expired or locked.")
    if not constant_time_equal(hash_otp(link.auditee_email, payload.otp, "MAGIC_LINK", token_hash), ch.otp_hash):
        ch.attempts += 1
        if ch.attempts >= ch.max_attempts:
            ch.consumed_at_utc = now
        await session.commit()
        raise HTTPException(status_code=401, detail="Invalid OTP.")
    ch.consumed_at_utc = now
    raw_sess = generate_opaque_token()
    expires_at = now + timedelta(minutes=settings.magic_session_ttl_minutes)
    session.add(
        AuthSession(
            token_hash=sha256_hex(raw_sess),
            session_tier="AUDITEE_SCOPED",
            actor_email=link.auditee_email,
            actor_role="AUDITEE_SCOPED",
            is_audit_function=False,
            scoped_target_module=link.target_module,
            scoped_target_record_id=link.target_record_id,
            last_activity_utc=now,
            expires_at_utc=expires_at,
        )
    )
    await session.commit()
    set_session_cookie(response, raw_sess, settings.magic_session_ttl_minutes * 60)
    return {"ok": True, "target_record_id": link.target_record_id}
