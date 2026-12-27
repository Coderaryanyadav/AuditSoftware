"""Production async SMTP email transport via aiosmtplib (Zero simulated inbox)."""
from email.message import EmailMessage

import aiosmtplib
from fastapi import HTTPException, status

from app.core.config import get_settings

settings = get_settings()


async def send_smtp_email(recipient: str, subject: str, body_text: str) -> None:
    """
    Send transactional email (Tier 1 OTP / Tier 2 Magic Link) via configured bank SMTP relay.
    Never logs plaintext OTP values and never falls back to a simulated inbox.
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
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Failed to deliver email via SMTP relay: {type(exc).__name__}",
        ) from exc
