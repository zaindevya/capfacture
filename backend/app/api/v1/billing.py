"""Stripe Checkout and idempotent webhook endpoints (SWE-WRK-001, SWE-WRK-002)."""

from __future__ import annotations

import logging
import uuid
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime, timedelta
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.core.logging import log_event
from app.core.security import (
    AuthContext,
    get_optional_auth,
    get_owned_job,
    get_valid_anon_token_from_request,
)
from app.db.models import Job, StripeEvent, Workspace
from app.db.session import get_db
from app.modules.billing.service import (
    build_checkout_urls,
    create_stripe_checkout_session,
    is_cabinet_pass_sellable,
    resolve_cabinet_pass_expiry,
    verify_stripe_webhook,
)
from app.worker.app import procrastinate_app
from app.worker.tasks import defer_enrich_csv_job

router = APIRouter(prefix="/api/v1", tags=["billing"])

EnqueueFn = Callable[[str], Awaitable[None]]

MIN_CHECKOUT_TTL = timedelta(hours=2)
_PAID_EVENT_TYPES = frozenset(
    {"checkout.session.completed", "checkout.session.async_payment_succeeded"}
)


async def _default_billing_enqueue(job_id: str) -> None:
    async with procrastinate_app.open_async():
        await defer_enrich_csv_job(job_id)


def get_billing_enqueue_fn() -> EnqueueFn:
    """Dependency returning the async job enqueue callable for unlocked CSV jobs."""
    return _default_billing_enqueue


class CheckoutRequest(BaseModel):
    """Request body to initiate a Stripe Checkout session."""

    plan: Literal["SME_UNLOCK", "CABINET_PASS"]
    job_id: uuid.UUID | None = None


@router.post("/billing/checkout", status_code=200)
async def create_checkout(
    payload: CheckoutRequest,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    auth: Annotated[AuthContext | None, Depends(get_optional_auth)],
) -> dict[str, str]:
    """Create a Stripe Checkout Session for SME_UNLOCK (79 € HT) or CABINET_PASS (299 € HT)."""
    if payload.plan == "SME_UNLOCK":
        if payload.job_id is None:
            raise HTTPException(
                status_code=400,
                detail="L'identifiant du traitement (job_id) est requis pour le déblocage fichier.",
            )

        anon_token = get_valid_anon_token_from_request(request)
        workspace_id = auth.workspace.id if auth is not None else None
        job = await get_owned_job(payload.job_id, db, anon_token, workspace_id=workspace_id)

        if job.is_unlocked:
            raise HTTPException(
                status_code=409,
                detail="Ce traitement est déjà débloqué.",
            )

        if job.expires_at - datetime.now(UTC) < MIN_CHECKOUT_TTL:
            raise HTTPException(
                status_code=409,
                detail=(
                    "Ce fichier expire bientôt — veuillez le téléverser à nouveau "
                    "avant de procéder au paiement."
                ),
            )

        if not settings.stripe_secret_key or not settings.stripe_price_sme_unlock:
            raise HTTPException(
                status_code=503,
                detail="Le paiement en ligne Stripe n'est pas configuré sur cet environnement.",
            )

        success_url, cancel_url = build_checkout_urls("SME_UNLOCK", job.id)
        checkout_url = await create_stripe_checkout_session(
            price_id=settings.stripe_price_sme_unlock,
            metadata={"plan": "SME_UNLOCK", "job_id": str(job.id)},
            success_url=success_url,
            cancel_url=cancel_url,
            customer_email=auth.user.email if auth is not None else None,
        )
        log_event(
            logging.INFO,
            "stripe_checkout_created",
            module="billing",
            plan="SME_UNLOCK",
            job_id=job.id,
        )
        return {"checkout_url": checkout_url}

    # CABINET_PASS
    if auth is None:
        raise HTTPException(
            status_code=401,
            detail="Authentification requise pour souscrire au Pack Cabinet.",
        )

    if auth.is_cabinet_active:
        raise HTTPException(
            status_code=409,
            detail="Votre espace dispose déjà d'un Pack Cabinet actif.",
        )

    if not is_cabinet_pass_sellable(settings.cabinet_pass_expiry):
        raise HTTPException(
            status_code=503,
            detail="Le Pack Cabinet n'est plus disponible à la vente.",
        )

    if not settings.stripe_secret_key or not settings.stripe_price_cabinet_pass:
        raise HTTPException(
            status_code=503,
            detail="Le paiement en ligne Stripe n'est pas configuré sur cet environnement.",
        )

    success_url, cancel_url = build_checkout_urls("CABINET_PASS", None)
    checkout_url = await create_stripe_checkout_session(
        price_id=settings.stripe_price_cabinet_pass,
        metadata={"plan": "CABINET_PASS", "workspace_id": str(auth.workspace.id)},
        success_url=success_url,
        cancel_url=cancel_url,
        customer_email=auth.user.email,
    )
    log_event(
        logging.INFO,
        "stripe_checkout_created",
        module="billing",
        plan="CABINET_PASS",
        workspace_id=str(auth.workspace.id),
    )
    return {"checkout_url": checkout_url}


def _enqueue_failed_http_error() -> HTTPException:
    return HTTPException(
        status_code=500,
        detail="Traitement du paiement temporairement indisponible. Nouvelle tentative en cours.",
    )


async def _forget_stripe_event(db: AsyncSession, event_row: StripeEvent, event_id: str) -> None:
    """Delete the idempotency row so Stripe's retry is processed instead of ignored."""
    try:
        await db.delete(event_row)
        await db.commit()
    except Exception:
        await db.rollback()
        log_event(
            logging.CRITICAL,
            "stripe_event_rollback_failed",
            module="billing",
            event_id=event_id,
        )


async def _handle_sme_unlock(
    db: AsyncSession,
    enqueue: EnqueueFn,
    *,
    event_row: StripeEvent,
    event_id: str,
    event_type: str,
    raw_job_id: str,
) -> dict[str, str] | None:
    """Unlock a paid job. Return a response dict, or None when the metadata is unusable."""
    try:
        job_id = uuid.UUID(raw_job_id)
    except ValueError:
        return None

    job = await db.get(Job, job_id)
    now = datetime.now(UTC)
    if job is None or job.expires_at < now:
        # Customer paid for a file that is already purged/expired: never leave it RUNNING.
        if job is not None:
            job.status = "FAILED"
        await db.commit()
        log_event(
            logging.CRITICAL,
            "stripe_unlock_failed_expired",
            module="billing",
            event_id=event_id,
            event_type=event_type,
            job_id=job_id,
            plan="SME_UNLOCK",
            reason="EXPIRED_AT_PAYMENT",
        )
        return {"status": "expired_refund_required"}

    job.is_unlocked = True
    is_csv = job.job_type == "CSV_CLEAN"
    if is_csv and job.status in {"PARTIAL_FREE", "PENDING"}:
        job.status = "RUNNING"
    await db.commit()

    if is_csv:
        try:
            await enqueue(str(job.id))
        except Exception as exc:
            log_event(
                logging.CRITICAL,
                "stripe_unlock_enqueue_failed",
                module="billing",
                event_id=event_id,
                event_type=event_type,
                job_id=job.id,
                error_type=type(exc).__name__,
            )
            await _forget_stripe_event(db, event_row, event_id)
            raise _enqueue_failed_http_error() from exc

    log_event(
        logging.INFO,
        "stripe_webhook_processed",
        module="billing",
        event_id=event_id,
        event_type=event_type,
        plan="SME_UNLOCK",
        job_id=job.id,
    )
    return {"status": "ok"}


async def _handle_cabinet_pass(
    db: AsyncSession,
    *,
    event_id: str,
    event_type: str,
    raw_workspace_id: str,
) -> dict[str, str] | None:
    """Activate a Cabinet Pack. Return a response dict, or None when the metadata is unusable."""
    try:
        workspace_id = uuid.UUID(raw_workspace_id)
    except ValueError:
        return None

    workspace = await db.get(Workspace, workspace_id)
    if workspace is None:
        return None

    new_expiry = resolve_cabinet_pass_expiry(settings.cabinet_pass_expiry)
    if workspace.expires_at is not None and workspace.expires_at > new_expiry:
        new_expiry = workspace.expires_at
    workspace.pass_tier = "CABINET"
    workspace.expires_at = new_expiry
    await db.commit()
    log_event(
        logging.INFO,
        "stripe_webhook_processed",
        module="billing",
        event_id=event_id,
        event_type=event_type,
        plan="CABINET_PASS",
        workspace_id=str(workspace.id),
    )
    return {"status": "ok"}


@router.post("/webhooks/stripe", status_code=200)
async def stripe_webhook(
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    enqueue: Annotated[EnqueueFn, Depends(get_billing_enqueue_fn)],
) -> dict[str, str]:
    """Handle signed Stripe webhook events idempotently via stripe_events."""
    if not settings.stripe_webhook_secret:
        raise HTTPException(
            status_code=503,
            detail="Le webhook Stripe n'est pas configuré sur cet environnement.",
        )

    sig_header = request.headers.get("stripe-signature")
    if not sig_header:
        raise HTTPException(
            status_code=400,
            detail="En-tête Stripe-Signature manquant.",
        )

    body = await request.body()
    event = verify_stripe_webhook(body, sig_header)

    event_id = str(event.get("id") or "").strip()
    event_type = str(event.get("type") or "").strip()
    if not event_id:
        raise HTTPException(
            status_code=400,
            detail="Événement Stripe invalide (identifiant manquant).",
        )

    existing = await db.get(StripeEvent, event_id)
    if existing is not None:
        log_event(
            logging.INFO,
            "stripe_webhook_duplicate",
            module="billing",
            event_id=event_id,
            event_type=event_type,
        )
        return {"status": "duplicate_ignored"}

    event_row = StripeEvent(event_id=event_id)
    try:
        db.add(event_row)
        await db.flush()
    except IntegrityError:
        await db.rollback()
        log_event(
            logging.INFO,
            "stripe_webhook_duplicate",
            module="billing",
            event_id=event_id,
            event_type=event_type,
        )
        return {"status": "duplicate_ignored"}

    if event_type in _PAID_EVENT_TYPES:
        session_obj = (event.get("data") or {}).get("object") or {}
        if (
            event_type == "checkout.session.async_payment_succeeded"
            or session_obj.get("payment_status") == "paid"
        ):
            metadata = session_obj.get("metadata") or {}
            plan = metadata.get("plan")
            outcome: dict[str, str] | None = None

            if plan == "SME_UNLOCK" and metadata.get("job_id"):
                outcome = await _handle_sme_unlock(
                    db,
                    enqueue,
                    event_row=event_row,
                    event_id=event_id,
                    event_type=event_type,
                    raw_job_id=str(metadata["job_id"]),
                )
            elif plan == "CABINET_PASS" and metadata.get("workspace_id"):
                outcome = await _handle_cabinet_pass(
                    db,
                    event_id=event_id,
                    event_type=event_type,
                    raw_workspace_id=str(metadata["workspace_id"]),
                )
            if outcome is not None:
                return outcome

    await db.commit()
    log_event(
        logging.INFO,
        "stripe_webhook_ignored",
        module="billing",
        event_id=event_id,
        event_type=event_type,
    )
    return {"status": "ignored"}
