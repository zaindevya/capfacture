"""HMAC-SHA256 anonymous session cookies and strict tenant isolation (SWE-SEC-001, SWE-SEC-002)."""

from __future__ import annotations

import hashlib
import hmac
import secrets
import uuid
from datetime import UTC, datetime

from fastapi import HTTPException, Request, Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.db.models import Job

ANON_COOKIE_NAME = "anon_session_token"


def _sign_raw_token(raw: str) -> str:
    return hmac.new(
        settings.anon_session_secret.encode("utf-8"),
        raw.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()


def create_signed_anon_token() -> str:
    """Mint a new HMAC-SHA256 signed anonymous session token."""
    raw = secrets.token_urlsafe(32)
    sig = _sign_raw_token(raw)
    return f"{raw}.{sig}"


def verify_signed_anon_token(token: str | None) -> str | None:
    """Verify an HMAC-SHA256 signed anonymous session token, returning it if valid."""
    if not token or "." not in token:
        return None
    raw, sig = token.rsplit(".", maxsplit=1)
    if not raw or not sig:
        return None
    expected = _sign_raw_token(raw)
    if not hmac.compare_digest(sig, expected):
        return None
    return token


def set_anon_cookie(response: Response, token: str) -> None:
    """Attach the signed HttpOnly SameSite=Lax anonymous session cookie."""
    response.set_cookie(
        key=ANON_COOKIE_NAME,
        value=token,
        httponly=True,
        samesite="lax",
        secure=settings.cookie_secure,
        max_age=86400,
        path="/",
    )


def get_valid_anon_token_from_request(request: Request) -> str | None:
    """Extract and verify the anonymous session cookie from the incoming request."""
    return verify_signed_anon_token(request.cookies.get(ANON_COOKIE_NAME))


async def get_owned_job(
    job_id: uuid.UUID,
    db: AsyncSession,
    anon_token: str | None,
) -> Job:
    """Load a job enforcing strict tenant isolation (404) and 24h TTL (410 Gone)."""
    if not anon_token:
        raise HTTPException(status_code=404, detail="Traitement introuvable.")

    stmt = select(Job).where(Job.id == job_id, Job.anon_session_token == anon_token)
    job = (await db.execute(stmt)).scalar_one_or_none()
    if job is None:
        raise HTTPException(status_code=404, detail="Traitement introuvable.")

    if job.expires_at < datetime.now(UTC):
        raise HTTPException(
            status_code=410,
            detail="Ce fichier a expiré (purge RGPD 24h).",
        )

    return job
