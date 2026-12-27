import hashlib
import hmac
import secrets
from collections import defaultdict, deque
from datetime import UTC, datetime, timedelta

from fastapi import Response

from app.core.config import get_settings

settings = get_settings()
_rate_buckets: dict[str, deque[datetime]] = defaultdict(deque)


def generate_otp_code() -> str:
    return f"{secrets.randbelow(1_000_000):06d}"


def generate_opaque_token(nbytes: int = 32) -> str:
    return secrets.token_urlsafe(nbytes)


def sha256_hex(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def hash_otp(email: str, otp_code: str, purpose: str, scope_hash: str = "") -> str:
    if not settings.secret_key:
        raise RuntimeError("SECRET_KEY must be configured before hashing OTPs.")
    msg = f"{email.strip().lower()}|{otp_code.strip()}|{purpose}|{scope_hash}".encode("utf-8")
    key = settings.secret_key.encode("utf-8")
    return hmac.new(key, msg, hashlib.sha256).hexdigest()


def constant_time_equal(hex_a: str, hex_b: str) -> bool:
    return hmac.compare_digest(hex_a.encode("utf-8"), hex_b.encode("utf-8"))


def check_otp_rate_limit(key: str) -> bool:
    now = datetime.now(UTC)
    cutoff = now - timedelta(minutes=settings.otp_rate_limit_window_minutes)
    # Periodically evict stale keys to prevent unbounded memory growth
    if len(_rate_buckets) > 1024:
        stale = [k for k, dq in _rate_buckets.items() if not dq or dq[-1] < cutoff]
        for k in stale:
            _rate_buckets.pop(k, None)
    bucket = _rate_buckets[key]
    while bucket and bucket[0] < cutoff:
        bucket.popleft()
    if len(bucket) >= settings.otp_rate_limit_max:
        return False
    bucket.append(now)
    return True


async def check_otp_rate_limit_db(session, email: str, ip: str | None = None) -> bool:
    """Shared PostgreSQL-backed OTP rate limiter (NAT-safe: strict per-email, separate higher per-IP ceiling)."""
    from sqlalchemy import func, select

    from app.models.foundation import OtpChallenge

    cutoff = datetime.now(UTC) - timedelta(minutes=settings.otp_rate_limit_window_minutes)
    email_count = (
        await session.execute(
            select(func.count(OtpChallenge.id)).where(
                OtpChallenge.email == email.strip().lower(),
                OtpChallenge.created_at_utc >= cutoff,
            )
        )
    ).scalar_one()
    if int(email_count or 0) >= settings.otp_rate_limit_max:
        return False
    if ip and ip != "unknown":
        ip_limit = max(50, settings.otp_rate_limit_max * 10)
        ip_count = (
            await session.execute(
                select(func.count(OtpChallenge.id)).where(
                    OtpChallenge.request_ip == ip,
                    OtpChallenge.created_at_utc >= cutoff,
                )
            )
        ).scalar_one()
        if int(ip_count or 0) >= ip_limit:
            return False
    return True


def set_session_cookie(response: Response, raw_token: str, max_age_seconds: int) -> None:
    response.set_cookie(
        key=settings.session_cookie_name,
        value=raw_token,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="strict",
        max_age=max_age_seconds,
        path="/",
    )


def clear_session_cookie(response: Response) -> None:
    response.delete_cookie(
        key=settings.session_cookie_name,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="strict",
        path="/",
    )
