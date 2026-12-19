"""Stripe Checkout and idempotent webhook endpoints (SWE-WRK-001, SWE-WRK-002)."""

from __future__ import annotations

import logging
import uuid
from collections.abc import Awaitable, Callable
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
    parse_cabinet_pass_expiry,
    verify_stripe_webhook,
)
from app.worker.app import procrastinate_app
from app.worker.tasks import enrich_csv_job

router = APIRouter(prefix="/api/v1", tags=["billing"])

EnqueueFn = Callable[[str], Awaitable[None]]


async def _default_billing_enqueue(job_id: str) -> None:
    async with procrastinate_app.open_async():
        await enrich_csv_job.defer_async(job_id=job_id)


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

    try:
        db.add(StripeEvent(event_id=event_id))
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

    if event_type == "checkout.session.completed":
        session_obj = (event.get("data") or {}).get("object") or {}
        if session_obj.get("payment_status") == "paid":
            metadata = session_obj.get("metadata") or {}
            plan = metadata.get("plan")

            if plan == "SME_UNLOCK" and metadata.get("job_id"):
                try:
                    job_id = uuid.UUID(str(metadata["job_id"]))
                except ValueError:
                    job_id = None

                if job_id is not None:
                    job = await db.get(Job, job_id)
                    if job is not None:
                        job.is_unlocked = True
                        if job.job_type == "CSV_CLEAN" and job.status in {
                            "PARTIAL_FREE",
                            "PENDING",
                        }:
                            job.status = "RUNNING"
                        await db.commit()
                        if job.job_type == "CSV_CLEAN":
                            await enqueue(str(job.id))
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

            if plan == "CABINET_PASS" and metadata.get("workspace_id"):
                try:
                    workspace_id = uuid.UUID(str(metadata["workspace_id"]))
                except ValueError:
                    workspace_id = None

                if workspace_id is not None:
                    workspace = await db.get(Workspace, workspace_id)
                    if workspace is not None:
                        workspace.pass_tier = "CABINET"
                        workspace.expires_at = parse_cabinet_pass_expiry(
                            settings.cabinet_pass_expiry
                        )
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

    await db.commit()
    log_event(
        logging.INFO,
        "stripe_webhook_ignored",
        module="billing",
        event_id=event_id,
        event_type=event_type,
    )
    return {"status": "ignored"}
