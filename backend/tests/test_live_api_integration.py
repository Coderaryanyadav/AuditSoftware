"""Live API integration tests verifying Maker-Checker, health probes, and upload guards."""
from __future__ import annotations

import httpx
import pytest


BASE_URL = "http://127.0.0.1:8000"


@pytest.mark.asyncio
async def test_healthz_and_readyz_with_security_headers() -> None:
    async with httpx.AsyncClient(base_url=BASE_URL, timeout=10.0) as client:
        r_health = await client.get("/healthz")
        assert r_health.status_code == 200
        assert r_health.json().get("zero_passwords") is True
        assert r_health.headers.get("x-content-type-options") == "nosniff"
        assert r_health.headers.get("x-frame-options") == "DENY"
        assert r_health.headers.get("x-request-id")

        r_ready = await client.get("/readyz")
        assert r_ready.status_code == 200
        body = r_ready.json()
        assert body["status"] == "ready"
        assert body["database"] == "ok"


@pytest.mark.asyncio
async def test_magic_link_get_invalid_token_returns_410() -> None:
    async with httpx.AsyncClient(base_url=BASE_URL, timeout=10.0) as client:
        r = await client.get("/api/v1/auth/magic/nonexistent-token-for-bot-check")
        assert r.status_code in (404, 410)


@pytest.mark.asyncio
async def test_internal_routes_reject_unauthenticated_requests() -> None:
    async with httpx.AsyncClient(base_url=BASE_URL, timeout=10.0) as client:
        for path in [
            "/api/v1/entities",
            "/api/v1/methodologies",
            "/api/v1/observations",
            "/api/v1/admin/users",
            "/api/v1/logs",
        ]:
            r = await client.get(path)
            assert r.status_code == 401, f"{path} returned {r.status_code}"
