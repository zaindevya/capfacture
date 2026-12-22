"""HMAC-SHA256 anonymous sessions, HS256 JWT cabinet auth, and tenant isolation."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Annotated

from fastapi import Depends, HTTPException, Request, Response
from sqlalchemy import and_, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.db.models import Job, User, Workspace
from app.db.session import get_db

ANON_COOKIE_NAME = "anon_session_token"
ACCESS_COOKIE_NAME = "access_token"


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


def hash_magic_token(raw_token: str) -> str:
    """Return the SHA-256 hex digest of a single-use magic-link token."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(segment: str) -> bytes:
    padding = "=" * (-len(segment) % 4)
    return base64.urlsafe_b64decode(segment + padding)


def _sign_jwt_input(signing_input: bytes) -> str:
    sig = hmac.new(
        settings.jwt_secret.encode("utf-8"),
        signing_input,
        hashlib.sha256,
    ).digest()
    return _b64url_encode(sig)


def create_access_token(
    user_id: uuid.UUID,
    workspace_id: uuid.UUID,
    *,
    ttl_seconds: int | None = None,
) -> str:
    """Mint an HS256-signed JWT for an authenticated cabinet user."""
    now = int(datetime.now(UTC).timestamp())
    ttl = settings.jwt_ttl_seconds if ttl_seconds is None else ttl_seconds
    header = {"alg": "HS256", "typ": "JWT"}
    payload = {
        "sub": str(user_id),
        "wid": str(workspace_id),
        "iat": now,
        "exp": now + ttl,
    }
    header_b64 = _b64url_encode(json.dumps(header, separators=(",", ":")).encode("utf-8"))
    payload_b64 = _b64url_encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
    sig_b64 = _sign_jwt_input(signing_input)
    return f"{header_b64}.{payload_b64}.{sig_b64}"


def verify_access_token(token: str | None) -> tuple[uuid.UUID, uuid.UUID] | None:
    """Verify an HS256 JWT and return (user_id, workspace_id) if valid and unexpired."""
    if not token:
        return None
    parts = token.split(".")
    if len(parts) != 3:
        return None

    header_b64, payload_b64, sig_b64 = parts
    signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
    expected_sig = _sign_jwt_input(signing_input)
    if not hmac.compare_digest(sig_b64, expected_sig):
        return None

    try:
        header = json.loads(_b64url_decode(header_b64))
        payload = json.loads(_b64url_decode(payload_b64))
    except Exception:
        return None

    if header.get("alg") != "HS256":
        return None

    exp = payload.get("exp")
    if not isinstance(exp, int) or exp <= int(datetime.now(UTC).timestamp()):
        return None

    try:
        user_id = uuid.UUID(str(payload.get("sub")))
        workspace_id = uuid.UUID(str(payload.get("wid")))
    except (ValueError, TypeError):
        return None

    return user_id, workspace_id


def set_access_cookie(response: Response, token: str) -> None:
    """Attach the signed HttpOnly SameSite=Lax JWT session cookie."""
    response.set_cookie(
        key=ACCESS_COOKIE_NAME,
        value=token,
        httponly=True,
        samesite="lax",
        secure=settings.cookie_secure,
        max_age=settings.jwt_ttl_seconds,
        path="/",
    )


def clear_access_cookie(response: Response) -> None:
    """Clear the JWT session cookie."""
    response.delete_cookie(
        key=ACCESS_COOKIE_NAME,
        httponly=True,
        samesite="lax",
        secure=settings.cookie_secure,
        path="/",
    )


@dataclass(frozen=True)
class AuthContext:
    """Authenticated user and owning workspace."""

    user: User
    workspace: Workspace

    @property
    def is_pme_active(self) -> bool:
        """Return True when the workspace has an active non-expired Pass PME."""
        if self.workspace.pass_tier != "PME":
            return False
        if self.workspace.expires_at is None:
            return False
        return self.workspace.expires_at > datetime.now(UTC)

    @property
    def is_cabinet_active(self) -> bool:
        """Return True when the workspace has an active non-expired Cabinet Pack."""
        if self.workspace.pass_tier != "CABINET":
            return False
        if self.workspace.expires_at is None:
            return False
        return self.workspace.expires_at > datetime.now(UTC)

    @property
    def has_paid_pass(self) -> bool:
        """Return True when the workspace has an active Pass PME or Pack Cabinet."""
        return self.is_pme_active or self.is_cabinet_active


async def get_optional_auth(
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> AuthContext | None:
    """Resolve authenticated user + workspace from the access_token cookie, if present."""
    parsed = verify_access_token(request.cookies.get(ACCESS_COOKIE_NAME))
    if parsed is None:
        return None
    user_id, workspace_id = parsed

    stmt = (
        select(User, Workspace)
        .join(Workspace, User.workspace_id == Workspace.id)
        .where(User.id == user_id, Workspace.id == workspace_id)
    )
    row = (await db.execute(stmt)).first()
    if row is None:
        return None
    user, workspace = row
    return AuthContext(user=user, workspace=workspace)


async def require_auth(
    auth: Annotated[AuthContext | None, Depends(get_optional_auth)],
) -> AuthContext:
    """Require an authenticated cabinet user session."""
    if auth is None:
        raise HTTPException(
            status_code=401,
            detail="Authentification requise pour accéder à cet espace.",
        )
    return auth


async def require_active_cabinet(
    auth: Annotated[AuthContext, Depends(require_auth)],
) -> AuthContext:
    """Require an active Cabinet Pack (SWE-WRK-002)."""
    if not auth.is_cabinet_active:
        raise HTTPException(
            status_code=403,
            detail="Un Pack Cabinet actif est requis pour accéder à cette fonctionnalité.",
        )
    return auth


async def get_owned_job(
    job_id: uuid.UUID,
    db: AsyncSession,
    anon_token: str | None = None,
    *,
    workspace_id: uuid.UUID | None = None,
) -> Job:
    """Load a job enforcing strict tenant isolation (404) and 24h TTL (410 Gone)."""
    filters = []
    if workspace_id is not None:
        filters.append(Job.workspace_id == workspace_id)
    if anon_token is not None:
        filters.append(and_(Job.workspace_id.is_(None), Job.anon_session_token == anon_token))

    if not filters:
        raise HTTPException(status_code=404, detail="Traitement introuvable.")

    stmt = select(Job).where(Job.id == job_id, or_(*filters))
    job = (await db.execute(stmt)).scalar_one_or_none()
    if job is None:
        raise HTTPException(status_code=404, detail="Traitement introuvable.")

    if job.expires_at < datetime.now(UTC):
        raise HTTPException(
            status_code=410,
            detail="Ce fichier a expiré (purge RGPD 24h).",
        )

    return job
