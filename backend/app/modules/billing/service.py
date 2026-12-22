"""Stripe Checkout session creation and webhook signature verification."""

from __future__ import annotations

import asyncio
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any, Literal

import stripe
from fastapi import HTTPException

from app.config import settings


def parse_cabinet_pass_expiry(raw: str) -> datetime:
    """Parse an ISO-8601 UTC timestamp string into a timezone-aware UTC datetime."""
    normalized = raw.strip()
    if normalized.endswith("Z"):
        normalized = f"{normalized[:-1]}+00:00"
    dt = datetime.fromisoformat(normalized)
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


CABINET_PASS_MIN_VALIDITY = timedelta(days=30)


def is_cabinet_pass_sellable(raw: str, now: datetime | None = None) -> bool:
    """Return False once the fixed pass end date is less than 30 days away (fail-closed)."""
    current = now or datetime.now(UTC)
    return parse_cabinet_pass_expiry(raw) >= current + CABINET_PASS_MIN_VALIDITY


def resolve_cabinet_pass_expiry(raw: str, now: datetime | None = None) -> datetime:
    """Return the configured pass end date, never earlier than ``now + 30 days``.

    Protects a customer who already paid (webhook) from receiving an instantly-expired pass
    when ``CABINET_PASS_EXPIRY`` is stale.
    """
    current = now or datetime.now(UTC)
    return max(parse_cabinet_pass_expiry(raw), current + CABINET_PASS_MIN_VALIDITY)


def build_checkout_urls(
    plan: Literal["PME_PASS", "CABINET_PASS"],
    job_id: uuid.UUID | None,
) -> tuple[str, str]:
    """Build Stripe Checkout success and cancel URLs for the requested plan."""
    frontend_base = settings.frontend_origin.split(",")[0].strip().rstrip("/")
    configured_success = settings.stripe_success_url.strip()
    configured_cancel = settings.stripe_cancel_url.strip()

    if job_id is not None:
        job_id_str = str(job_id)
        success_url = (
            configured_success.format(job_id=job_id_str)
            if configured_success and "{job_id}" in configured_success
            else f"{frontend_base}/jobs/{job_id_str}?payment=success"
        )
        cancel_url = (
            configured_cancel.format(job_id=job_id_str)
            if configured_cancel and "{job_id}" in configured_cancel
            else f"{frontend_base}/jobs/{job_id_str}?payment=cancel"
        )
        return success_url, cancel_url

    if plan == "PME_PASS":
        success_url = (
            configured_success
            if configured_success and "{job_id}" not in configured_success
            else f"{frontend_base}/tarifs?payment=success&plan=pme"
        )
        cancel_url = (
            configured_cancel
            if configured_cancel and "{job_id}" not in configured_cancel
            else f"{frontend_base}/tarifs?payment=cancel"
        )
        return success_url, cancel_url

    success_url = (
        configured_success
        if configured_success and "{job_id}" not in configured_success
        else f"{frontend_base}/cabinet?payment=success"
    )
    cancel_url = (
        configured_cancel
        if configured_cancel and "{job_id}" not in configured_cancel
        else f"{frontend_base}/cabinet?payment=cancel"
    )
    return success_url, cancel_url


async def create_stripe_checkout_session(
    *,
    price_id: str,
    metadata: dict[str, str],
    success_url: str,
    cancel_url: str,
    customer_email: str | None = None,
) -> str:
    """Create a Stripe Checkout Session and return its redirect URL."""
    kwargs: dict[str, Any] = {
        "api_key": settings.stripe_secret_key,
        "mode": "payment",
        "line_items": [{"price": price_id, "quantity": 1}],
        "metadata": metadata,
        "automatic_tax": {"enabled": True},
        "tax_id_collection": {"enabled": True},
        "success_url": success_url,
        "cancel_url": cancel_url,
    }
    if customer_email:
        kwargs["customer_email"] = customer_email

    try:
        session = await asyncio.to_thread(stripe.checkout.Session.create, **kwargs)
    except stripe.StripeError as exc:
        raise HTTPException(
            status_code=502,
            detail="Impossible d'initialiser la session de paiement Stripe.",
        ) from exc

    checkout_url = getattr(session, "url", None)
    if not checkout_url:
        raise HTTPException(
            status_code=502,
            detail="URL de paiement Stripe indisponible.",
        )
    return str(checkout_url)


def verify_stripe_webhook(payload: bytes, sig_header: str) -> dict[str, Any]:
    """Verify the Stripe-Signature header and return the parsed event dictionary."""
    try:
        event = stripe.Webhook.construct_event(
            payload=payload,
            sig_header=sig_header,
            secret=settings.stripe_webhook_secret,
        )
    except (ValueError, stripe.SignatureVerificationError) as exc:
        raise HTTPException(
            status_code=400,
            detail="Signature Stripe invalide.",
        ) from exc

    return dict(event)
