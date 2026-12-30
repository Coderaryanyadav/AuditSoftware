"""OWASP security headers, Origin CSRF check, and safe HTTP 500 error handling."""
from __future__ import annotations

import json
import logging
import re
import uuid
from urllib.parse import urlparse

from fastapi import Request, Response
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.config import get_settings

logger = logging.getLogger("sfb_rbia.security")
if not logger.handlers:
    _handler = logging.StreamHandler()
    _handler.setFormatter(logging.Formatter("%(message)s"))
    logger.addHandler(_handler)
logger.setLevel(logging.INFO)
logger.propagate = False
settings = get_settings()
_SAFE_REQUEST_ID_RE = re.compile(r"^[A-Za-z0-9._\-]{1,64}$")
_MAGIC_TOKEN_PATH_RE = re.compile(r"(/magic/)[^/]+")


def _safe_log_path(path: str) -> str:
    return _MAGIC_TOKEN_PATH_RE.sub(r"\1[REDACTED]", path)

SECURITY_HEADERS = {
    "Content-Security-Policy": "default-src 'self'; frame-ancestors 'none'; object-src 'none'; base-uri 'self'; form-action 'self'",
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
    "Cross-Origin-Opener-Policy": "same-origin",
    "Cross-Origin-Resource-Policy": "same-site",
}

STATE_CHANGING_METHODS = frozenset({"POST", "PUT", "PATCH", "DELETE"})


def log_security_event(event: str, **fields: object) -> None:
    """Emit structured SIEM-ready JSON log (Splunk / QRadar / ELK compatible)."""
    logger.info(json.dumps({"event": event, **fields}, default=str))


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        incoming_id = request.headers.get("x-request-id") or ""
        request_id = incoming_id if _SAFE_REQUEST_ID_RE.match(incoming_id) else str(uuid.uuid4())
        request.state.request_id = request_id

        # Strict Origin / Referer CSRF defense on state-changing requests
        if request.method in STATE_CHANGING_METHODS:
            origin = request.headers.get("origin")
            if not origin:
                referer = request.headers.get("referer")
                if referer:
                    parsed = urlparse(referer)
                    if parsed.scheme and parsed.netloc:
                        origin = f"{parsed.scheme}://{parsed.netloc}"
            allowed_origins = {settings.frontend_origin.rstrip("/")}
            is_local_env = settings.app_env.strip().lower() in ("development", "dev", "local", "test")
            if is_local_env:
                allowed_origins.update({"http://localhost:3000", "http://127.0.0.1:3000"})
            if not is_local_env and request.url.path.startswith("/api/") and not origin:
                log_security_event(
                    "CSRF_ORIGIN_MISSING",
                    request_id=request_id,
                    method=request.method,
                    path=_safe_log_path(request.url.path),
                )
                resp = JSONResponse(
                    status_code=403,
                    content={"detail": "CSRF Origin header required.", "request_id": request_id},
                )
                resp.headers["X-Request-ID"] = request_id
                return resp
            if origin and origin.rstrip("/") not in allowed_origins:
                log_security_event(
                    "CSRF_ORIGIN_BLOCKED",
                    request_id=request_id,
                    method=request.method,
                    path=_safe_log_path(request.url.path),
                    origin=origin,
                )
                resp = JSONResponse(
                    status_code=403,
                    content={"detail": "CSRF Origin validation failed.", "request_id": request_id},
                )
                resp.headers["X-Request-ID"] = request_id
                return resp

        try:
            response = await call_next(request)
        except Exception:
            safe_path = _safe_log_path(request.url.path)
            logger.exception("UNHANDLED_EXCEPTION path=%s request_id=%s", safe_path, request_id)
            log_security_event("UNHANDLED_EXCEPTION", request_id=request_id, path=safe_path)
            response = JSONResponse(
                status_code=500,
                content={"detail": "Internal server error.", "request_id": request_id},
            )

        refresh_cookie = getattr(request.state, "refresh_cookie", None)
        if refresh_cookie is not None and "set-cookie" not in {k.lower() for k in response.headers.keys()}:
            from app.core.security import set_session_cookie
            raw_token, max_age = refresh_cookie
            set_session_cookie(response, raw_token, max_age)

        for header, value in SECURITY_HEADERS.items():
            response.headers[header] = value
        if settings.cookie_secure or request.url.scheme == "https":
            response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        response.headers["X-Request-ID"] = request_id
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store, private"

        if response.status_code in (401, 403, 409, 422):
            log_security_event(
                "SECURITY_RESPONSE",
                request_id=request_id,
                status=response.status_code,
                method=request.method,
                path=_safe_log_path(request.url.path),
            )
        return response
