"""CORS middleware verification for frontend credentialed requests."""

from __future__ import annotations

import httpx
import pytest

from app.main import app


@pytest.mark.swe("SWE-SEC-002")
async def test_cors_allows_configured_frontend_origin_with_credentials() -> None:
    """Trusted FRONTEND_ORIGIN receives CORS headers with credentials enabled."""
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        resp = await client.options(
            "/api/v1/jobs/csv",
            headers={
                "Origin": "http://localhost:3000",
                "Access-Control-Request-Method": "POST",
            },
        )
    assert resp.status_code == 200
    assert resp.headers.get("access-control-allow-origin") == "http://localhost:3000"
    assert resp.headers.get("access-control-allow-credentials") == "true"


@pytest.mark.swe("SWE-SEC-002")
async def test_cors_blocks_untrusted_origin() -> None:
    """Untrusted origins do not receive Access-Control-Allow-Origin."""
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        resp = await client.options(
            "/api/v1/jobs/csv",
            headers={
                "Origin": "http://evil.example",
                "Access-Control-Request-Method": "POST",
            },
        )
    assert "access-control-allow-origin" not in resp.headers
