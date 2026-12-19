"""Offline unit tests for JWT auth, magic-link hashing, mailer, and branding validation."""

from __future__ import annotations

import uuid
from typing import Any

import httpx
import pytest
import respx

from app.api.v1.cabinet import detect_logo_format
from app.config import settings
from app.core.mailer import BrevoMailer, SmtpMailer, build_magic_link_email
from app.core.security import create_access_token, hash_magic_token, verify_access_token


@pytest.mark.swe("SWE-SEC-002")
def test_jwt_roundtrip_and_tamper_rejection() -> None:
    """Valid HS256 JWT verifies cleanly; tampered or expired tokens are rejected."""
    user_id = uuid.uuid4()
    workspace_id = uuid.uuid4()
    token = create_access_token(user_id, workspace_id, ttl_seconds=600)

    assert verify_access_token(token) == (user_id, workspace_id)

    header, payload, sig = token.split(".")
    tampered = f"{header}.{payload}.{'A' * len(sig)}"
    assert verify_access_token(tampered) is None
    assert verify_access_token("not-a-jwt") is None
    assert verify_access_token(None) is None


@pytest.mark.swe("SWE-SEC-002")
def test_jwt_expired_token_is_rejected() -> None:
    """Expired HS256 JWT returns None."""
    token = create_access_token(uuid.uuid4(), uuid.uuid4(), ttl_seconds=-10)
    assert verify_access_token(token) is None


@pytest.mark.swe("SWE-SEC-002")
def test_magic_token_hash_is_deterministic_sha256() -> None:
    """Magic-link tokens are hashed with SHA-256 and never stored raw."""
    raw = "example-secret-token"
    digest = hash_magic_token(raw)
    assert len(digest) == 64
    assert digest != raw
    assert digest == hash_magic_token(raw)


@pytest.mark.swe("SWE-WRK-002")
@pytest.mark.swe("SWE-NFR-001")
def test_magic_link_email_is_french_with_non_pa_disclaimer() -> None:
    """Magic-link email uses French copy, 15-min notice, and Solution Compatible disclaimer."""
    msg = build_magic_link_email(
        "cabinet@exemple.fr", "http://localhost:3000/auth/verify?token=abc"
    )
    assert "CapFacture" in msg.subject
    assert "15 minutes" in msg.text_body
    assert "Solution Compatible" in msg.text_body
    assert "http://localhost:3000/auth/verify?token=abc" in msg.html_body


@pytest.mark.swe("SWE-WRK-002")
async def test_brevo_mailer_sends_expected_payload() -> None:
    """BrevoMailer posts transactional JSON with api-key header."""
    mailer = BrevoMailer(api_key="test-key", api_url="https://api.brevo.com/v3/smtp/email")
    msg = build_magic_link_email(
        "cabinet@exemple.fr", "http://localhost:3000/auth/verify?token=xyz"
    )

    with respx.mock() as mock:
        route = mock.post("https://api.brevo.com/v3/smtp/email").mock(
            return_value=httpx.Response(201, json={"messageId": "<123>"})
        )
        await mailer.send(msg)

    assert route.called
    req = route.calls[0].request
    assert req.headers["api-key"] == "test-key"


@pytest.mark.swe("SWE-WRK-002")
async def test_smtp_mailer_sends_mime_message(monkeypatch: pytest.MonkeyPatch) -> None:
    """SmtpMailer sends MIME message via smtplib.SMTP without requiring a live server."""
    sent: list[Any] = []

    class FakeSMTP:
        def __init__(self, host: str, port: int, timeout: int = 10) -> None:
            self.host = host
            self.port = port

        def __enter__(self) -> FakeSMTP:
            return self

        def __exit__(self, *args: object) -> None:
            return None

        def send_message(self, mime: Any) -> None:
            sent.append(mime)

    monkeypatch.setattr("app.core.mailer.smtplib.SMTP", FakeSMTP)
    mailer = SmtpMailer(host=settings.smtp_host, port=settings.smtp_port)
    msg = build_magic_link_email(
        "cabinet@exemple.fr", "http://localhost:3000/auth/verify?token=xyz"
    )
    await mailer.send(msg)

    assert len(sent) == 1
    assert sent[0]["To"] == "cabinet@exemple.fr"


@pytest.mark.swe("SWE-WRK-002")
def test_logo_magic_byte_validation() -> None:
    """Only PNG and JPEG magic bytes are accepted for cabinet logos."""
    assert detect_logo_format(b"\x89PNG\r\n\x1a\nfake") == ("png", "image/png")
    assert detect_logo_format(b"\xff\xd8\xff\xe0fake") == ("jpg", "image/jpeg")
    assert detect_logo_format(b"<svg></svg>") is None
