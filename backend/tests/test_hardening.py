"""Security hardening: formula injection, upload cap, headers, production config guard."""

from __future__ import annotations

import httpx
import pytest
from pydantic import ValidationError

from app.config import Settings
from app.main import app
from app.modules.cleaner.exporter import _neutralize_formula


@pytest.mark.swe("SWE-SEC-001")
@pytest.mark.parametrize("value", ["=SUM(A1)", "+33612345678", "-1", "@cmd", "\tx"])
def test_formula_triggers_are_neutralized(value: str) -> None:
    """Cells starting with formula triggers are prefixed so spreadsheets never execute them."""
    assert _neutralize_formula(value).startswith("'")


@pytest.mark.swe("SWE-SEC-001")
def test_regular_values_are_untouched() -> None:
    """Ordinary client names are exported unchanged."""
    assert _neutralize_formula("ACME SAS") == "ACME SAS"


def valid_production_kwargs() -> dict[str, object]:
    """Minimal fully valid production configuration (shared with the fail-closed tests)."""
    return {
        "app_env": "production",
        "cookie_secure": True,
        "anon_session_secret": "x" * 40,
        "jwt_secret": "y" * 40,
        "llm_provider": "vertex_eu",
        "gcp_project_id": "tierscheck-eu",
        "s3_endpoint_url": "https://s3.fr-par.scw.cloud",
        "s3_access_key": "SCWXXXXXXXXXXXXXXXXX",
        "s3_secret_key": "s" * 36,
        "stripe_secret_key": "sk_live_x",
        "stripe_webhook_secret": "whsec_x",
    }


@pytest.mark.swe("SWE-SEC-002")
def test_production_rejects_default_secret() -> None:
    """Production refuses to start with the placeholder session secret."""
    with pytest.raises(ValidationError):
        Settings(app_env="production", cookie_secure=True)


@pytest.mark.swe("SWE-SEC-002")
def test_production_rejects_default_jwt_secret() -> None:
    """Production refuses to start with the placeholder JWT secret."""
    with pytest.raises(ValidationError):
        Settings(app_env="production", cookie_secure=True, anon_session_secret="x" * 40)


@pytest.mark.swe("SWE-SEC-002")
def test_production_accepts_strong_config() -> None:
    """Production starts with strong secrets and secure cookies."""
    cfg = Settings(**valid_production_kwargs())
    assert cfg.app_env == "production"


@pytest.mark.swe("SWE-SEC-002")
async def test_security_headers_present() -> None:
    """API responses carry defensive security headers."""
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        resp = await client.get("/api/v1/jobs/00000000-0000-0000-0000-000000000000/preview")
    assert resp.headers["x-content-type-options"] == "nosniff"
    assert resp.headers["x-frame-options"] == "DENY"
