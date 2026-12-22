"""Passwordless magic-link authentication endpoints (SWE-WRK-002, SWE-SEC-002)."""

from __future__ import annotations

import logging
import re
import secrets
import uuid
from datetime import UTC, datetime, timedelta
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, field_validator
from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.core.logging import log_event
from app.core.mailer import Mailer, build_magic_link_email, get_mailer
from app.core.rate_limit import client_ip, email_identity, enforce_rate_limit
from app.core.security import (
    AuthContext,
    clear_access_cookie,
    create_access_token,
    hash_magic_token,
    require_auth,
    set_access_cookie,
)
from app.db.models import Job, MagicLink, User, Workspace
from app.db.session import get_db

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class MagicLinkRequest(BaseModel):
    """Payload to request a passwordless magic-link email."""

    email: str

    @field_validator("email")
    @classmethod
    def _validate_email(cls, value: str) -> str:
        normalized = value.strip().lower()
        if not normalized or len(normalized) > 254 or not _EMAIL_RE.match(normalized):
            raise ValueError("Adresse e-mail invalide.")
        return normalized


class VerifyMagicLinkRequest(BaseModel):
    """Payload to verify and consume a single-use magic-link token."""

    token: str

    @field_validator("token")
    @classmethod
    def _validate_token(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("Jeton de connexion manquant.")
        return stripped


async def _count_workspace_live_pdf_audits(
    db: AsyncSession,
    workspace_id: uuid.UUID,
) -> int:
    """Count live (non-failed, unexpired) PDF audit jobs for a workspace."""
    stmt = select(func.count(Job.id)).where(
        Job.workspace_id == workspace_id,
        Job.job_type == "PDF_AUDIT",
        Job.status.in_(("PENDING", "RUNNING", "COMPLETED")),
        Job.expires_at > datetime.now(UTC),
    )
    return int((await db.execute(stmt)).scalar_one() or 0)


def _serialize_auth_context(auth: AuthContext, *, pdf_audits_used: int = 0) -> dict[str, Any]:
    pdf_audits_limit: int | None
    if auth.is_cabinet_active:
        pdf_audits_limit = None
    elif auth.is_pme_active:
        pdf_audits_limit = settings.pme_pdf_audit_limit
    else:
        pdf_audits_limit = 1

    return {
        "user": {
            "id": str(auth.user.id),
            "email": auth.user.email,
        },
        "workspace": {
            "id": str(auth.workspace.id),
            "name": auth.workspace.name,
            "pass_tier": auth.workspace.pass_tier,
            "expires_at": auth.workspace.expires_at.isoformat()
            if auth.workspace.expires_at
            else None,
            "is_pme_active": auth.is_pme_active,
            "is_cabinet_active": auth.is_cabinet_active,
            "has_paid_pass": auth.has_paid_pass,
            "pdf_audits_used": pdf_audits_used,
            "pdf_audits_limit": pdf_audits_limit,
            "has_logo": auth.workspace.logo_s3_key is not None,
        },
    }


@router.post("/magic-link", status_code=202)
async def request_magic_link(
    payload: MagicLinkRequest,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    mailer: Annotated[Mailer, Depends(get_mailer)],
) -> dict[str, str]:
    """Create user/workspace on first login, store SHA-256 token hash (15 min), send email."""
    # Throttle BEFORE any DB write or outbound e-mail to prevent mail-bombing and spam signups.
    enforce_rate_limit(
        "magic_link_ip",
        client_ip(request),
        limit=settings.rate_limit_magic_link_per_ip,
        window_seconds=settings.rate_limit_window_seconds,
    )
    enforce_rate_limit(
        "magic_link_email",
        email_identity(payload.email),
        limit=settings.rate_limit_magic_link_per_email,
        window_seconds=settings.rate_limit_window_seconds,
    )
    user = (await db.execute(select(User).where(User.email == payload.email))).scalar_one_or_none()

    if user is None:
        local_part = payload.email.split("@", 1)[0][:40] or "Cabinet"
        workspace = Workspace(name=f"Cabinet {local_part}", pass_tier="NONE")
        db.add(workspace)
        await db.flush()

        user = User(workspace_id=workspace.id, email=payload.email)
        db.add(user)
        await db.flush()

    raw_token = secrets.token_urlsafe(32)
    token_hash = hash_magic_token(raw_token)
    expires_at = datetime.now(UTC) + timedelta(minutes=settings.magic_link_ttl_minutes)

    db.add(MagicLink(token_hash=token_hash, user_id=user.id, expires_at=expires_at))
    await db.commit()

    base_url = settings.frontend_origin.split(",")[0].strip().rstrip("/")
    verify_url = f"{base_url}/auth/verify?token={raw_token}"
    message = build_magic_link_email(payload.email, verify_url)
    await mailer.send(message)

    log_event(
        logging.INFO,
        "magic_link_requested",
        module="auth",
        workspace_id=str(user.workspace_id),
    )
    return {
        "message": (
            "Un lien de connexion valable 15 minutes vient d'être envoyé à votre adresse e-mail."
        )
    }


@router.post("/verify", status_code=200)
async def verify_magic_link(
    payload: VerifyMagicLinkRequest,
    response: Response,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> dict[str, Any]:
    """Atomically consume a single-use magic link and issue an HttpOnly JWT session cookie."""
    token_hash = hash_magic_token(payload.token)
    now = datetime.now(UTC)

    stmt = (
        delete(MagicLink)
        .where(MagicLink.token_hash == token_hash, MagicLink.expires_at > now)
        .returning(MagicLink.user_id)
    )
    user_id = (await db.execute(stmt)).scalar_one_or_none()
    await db.commit()

    if user_id is None:
        raise HTTPException(
            status_code=400,
            detail=(
                "Ce lien de connexion est invalide ou a expiré. Veuillez demander un nouveau lien."
            ),
        )

    row = (
        await db.execute(
            select(User, Workspace)
            .join(Workspace, User.workspace_id == Workspace.id)
            .where(User.id == user_id)
        )
    ).first()
    if row is None:
        raise HTTPException(status_code=400, detail="Compte utilisateur introuvable.")

    user, workspace = row
    jwt_token = create_access_token(user.id, workspace.id)
    set_access_cookie(response, jwt_token)

    log_event(
        logging.INFO,
        "magic_link_verified",
        module="auth",
        workspace_id=str(workspace.id),
    )
    auth = AuthContext(user=user, workspace=workspace)
    pdf_audits_used = await _count_workspace_live_pdf_audits(db, workspace.id)
    return _serialize_auth_context(auth, pdf_audits_used=pdf_audits_used)


@router.get("/me", status_code=200)
async def get_me(
    auth: Annotated[AuthContext, Depends(require_auth)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> dict[str, Any]:
    """Return the authenticated user and workspace summary."""
    pdf_audits_used = await _count_workspace_live_pdf_audits(db, auth.workspace.id)
    return _serialize_auth_context(auth, pdf_audits_used=pdf_audits_used)


@router.post("/logout", status_code=200)
async def logout(response: Response) -> dict[str, str]:
    """Clear the authenticated JWT session cookie."""
    clear_access_cookie(response)
    return {"message": "Déconnexion effectuée."}
