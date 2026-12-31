"""Production async email transport via Resend HTTPS API or aiosmtplib (Zero simulated inbox)."""
import asyncio
import json
import logging
import os
import urllib.error
import urllib.request
from email.message import EmailMessage

import aiosmtplib
from fastapi import HTTPException, status

from app.core.config import get_settings

logger = logging.getLogger("sfb_rbia.smtp")
_MAX_ATTEMPTS = 2


def _send_resend_sync(api_key: str, sender: str, recipient: str, subject: str, body_text: str) -> None:
    payload = json.dumps(
        {
            "from": sender,
            "to": [recipient],
            "subject": subject,
            "text": body_text,
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        "https://api.resend.com/emails",
        data=payload,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "User-Agent": "pramaan-rbia/1.0",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        if resp.status >= 300:
            raise RuntimeError(f"Resend HTTP {resp.status}")


async def send_smtp_email(recipient: str, subject: str, body_text: str) -> None:
    """
    Send transactional email (Tier 1 OTP / Tier 2 Magic Link) via Resend HTTPS API
    (if RESEND_API_KEY is set) or configured bank SMTP relay.
    Retries transient failures once with short backoff. Never logs plaintext OTP values.
    """
    resend_key = os.environ.get("RESEND_API_KEY", "").strip()
    if resend_key:
        sender = os.environ.get("RESEND_FROM", "PRAMAAN RBIA <onboarding@resend.dev>").strip()
        try:
            await asyncio.to_thread(_send_resend_sync, resend_key, sender, recipient, subject, body_text)
            return
        except urllib.error.HTTPError as exc:
            err_body = exc.read().decode("utf-8", errors="replace")[:200]
            logger.error("Resend delivery failed (HTTP %s: %s)", exc.code, err_body)
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Failed to deliver email via Resend (HTTP {exc.code}): {err_body}",
            ) from exc
        except Exception as exc:
            logger.error("Resend delivery failed (%s: %s)", type(exc).__name__, str(exc)[:120])
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Failed to deliver email via Resend ({type(exc).__name__})",
            ) from exc

    cfg = get_settings()
    if not cfg.smtp_host:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="SMTP transport not configured. Set SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASS, and SMTP_FROM in .env.",
        )

    msg = EmailMessage()
    msg["From"] = cfg.smtp_from
    msg["To"] = recipient
    msg["Subject"] = subject
    msg.set_content(body_text)

    use_starttls = bool(cfg.smtp_starttls and not cfg.smtp_use_tls)
    last_exc: Exception | None = None
    for attempt in range(1, _MAX_ATTEMPTS + 1):
        try:
            await aiosmtplib.send(
                msg,
                hostname=cfg.smtp_host,
                port=cfg.smtp_port,
                username=cfg.smtp_user or None,
                password=cfg.smtp_pass or None,
                use_tls=cfg.smtp_use_tls,
                start_tls=use_starttls,
                timeout=15,
            )
            return
        except Exception as exc:
            last_exc = exc
            reason = str(exc).split("\n", 1)[0][:120]
            logger.warning(
                "SMTP delivery attempt %d/%d failed (%s: %s)",
                attempt,
                _MAX_ATTEMPTS,
                type(exc).__name__,
                reason,
            )
            if attempt < _MAX_ATTEMPTS:
                await asyncio.sleep(0.35 * attempt)

    reason = str(last_exc).split("\n", 1)[0][:120] if last_exc else "Unknown"
    logger.error("SMTP delivery failed after %d attempts (%s: %s)", _MAX_ATTEMPTS, type(last_exc).__name__, reason)
    raise HTTPException(
        status_code=status.HTTP_502_BAD_GATEWAY,
        detail=f"Failed to deliver email via SMTP relay ({type(last_exc).__name__}): {reason}",
    ) from last_exc
