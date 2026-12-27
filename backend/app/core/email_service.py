"""Production async SMTP email transport via aiosmtplib (Zero simulated inbox)."""
import asyncio
import logging
from email.message import EmailMessage

import aiosmtplib
from fastapi import HTTPException, status

from app.core.config import get_settings

logger = logging.getLogger("sfb_rbia.smtp")
settings = get_settings()
_MAX_ATTEMPTS = 2


async def send_smtp_email(recipient: str, subject: str, body_text: str) -> None:
    """
    Send transactional email (Tier 1 OTP / Tier 2 Magic Link) via configured bank SMTP relay.
    Retries transient failures once with short backoff. Never logs plaintext OTP values.
    """
    if not settings.smtp_host:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="SMTP transport not configured. Set SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASS, and SMTP_FROM in .env.",
        )

    msg = EmailMessage()
    msg["From"] = settings.smtp_from
    msg["To"] = recipient
    msg["Subject"] = subject
    msg.set_content(body_text)

    last_exc: Exception | None = None
    for attempt in range(1, _MAX_ATTEMPTS + 1):
        try:
            await aiosmtplib.send(
                msg,
                hostname=settings.smtp_host,
                port=settings.smtp_port,
                username=settings.smtp_user or None,
                password=settings.smtp_pass or None,
                use_tls=settings.smtp_use_tls,
                start_tls=settings.smtp_starttls and not settings.smtp_use_tls,
                timeout=15,
            )
            return
        except Exception as exc:
            last_exc = exc
            logger.warning("SMTP delivery attempt %d/%d failed (%s)", attempt, _MAX_ATTEMPTS, type(exc).__name__)
            if attempt < _MAX_ATTEMPTS:
                await asyncio.sleep(0.35 * attempt)

    logger.error("SMTP delivery failed after %d attempts (%s)", _MAX_ATTEMPTS, type(last_exc).__name__)
    raise HTTPException(
        status_code=status.HTTP_502_BAD_GATEWAY,
        detail=f"Failed to deliver email via SMTP relay: {type(last_exc).__name__}",
    ) from last_exc
