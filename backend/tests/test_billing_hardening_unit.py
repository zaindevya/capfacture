"""Offline tests: checkout guards and Stripe webhook reliability (P0-3, P1-1)."""

from __future__ import annotations

import logging
import uuid
from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx
import pytest
import stripe

from app.api.v1 import billing as billing_module
from app.api.v1.billing import get_billing_enqueue_fn
from app.config import settings
from app.core.security import AuthContext, get_optional_auth
from app.db.models import Job, StripeEvent, User, Workspace
from app.db.session import get_db
from app.main import app
from app.modules.billing.service import (
    is_cabinet_pass_sellable,
    resolve_cabinet_pass_expiry,
)
from tests.test_billing_unit import _FakeAsyncSession

_SIG = {"Stripe-Signature": "t=1,v1=ok"}


def _event(event_id: str, event_type: str, metadata: dict[str, str], paid: bool = True) -> dict:
    return {
        "id": event_id,
        "type": event_type,
        "data": {
            "object": {
                "payment_status": "paid" if paid else "unpaid",
                "metadata": metadata,
            }
        },
    }


def _csv_job(*, hours_left: float, status: str = "PARTIAL_FREE") -> Job:
    return Job(
        id=uuid.uuid4(),
        anon_session_token="tok.sig",
        job_type="CSV_CLEAN",
        status=status,
        is_unlocked=False,
        expires_at=datetime.now(UTC) + timedelta(hours=hours_left),
    )


async def _call(
    *,
    fake_db: _FakeAsyncSession,
    payload: dict | None,
    path: str,
    json: dict | None = None,
    enqueue: Any = None,
    auth: AuthContext | None = None,
    monkeypatch: pytest.MonkeyPatch,
) -> httpx.Response:
    async def _override_db() -> AsyncIterator[Any]:
        yield fake_db

    if payload is not None:
        monkeypatch.setattr(stripe.Webhook, "construct_event", lambda **kwargs: payload)
    app.dependency_overrides[get_db] = _override_db
    app.dependency_overrides[get_optional_auth] = lambda: auth
    if enqueue is not None:
        app.dependency_overrides[get_billing_enqueue_fn] = lambda: enqueue
    try:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            if payload is not None:
                return await client.post(path, content=b"{}", headers=_SIG)
            return await client.post(path, json=json)
    finally:
        app.dependency_overrides.clear()


def _auth(*, tier: str = "NONE") -> AuthContext:
    workspace = Workspace(
        id=uuid.uuid4(),
        name="Workspace",
        pass_tier=tier,
        expires_at=datetime.now(UTC) + timedelta(days=60) if tier in ("PME", "CABINET") else None,
    )
    return AuthContext(
        user=User(id=uuid.uuid4(), workspace_id=workspace.id, email="expert@cabinet.fr"),
        workspace=workspace,
    )


# ---------------------------------------------------------------------------
# Checkout guards
# ---------------------------------------------------------------------------


@pytest.mark.swe("SWE-WRK-001")
async def test_checkout_rejected_when_job_expires_in_less_than_two_hours(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """PME_PASS checkout with job_id returns 409 when < 2h of TTL remain; Stripe is not called."""
    job = _csv_job(hours_left=1.5)

    async def _owned(*_: Any, **__: Any) -> Job:
        return job

    async def _no_stripe(**_: Any) -> str:
        raise AssertionError("Stripe must not be called")

    monkeypatch.setattr(billing_module, "get_owned_job", _owned)
    monkeypatch.setattr(billing_module, "create_stripe_checkout_session", _no_stripe)
    resp = await _call(
        fake_db=_FakeAsyncSession(),
        payload=None,
        path="/api/v1/billing/checkout",
        json={"plan": "PME_PASS", "job_id": str(job.id)},
        auth=_auth(tier="NONE"),
        monkeypatch=monkeypatch,
    )
    assert resp.status_code == 409
    assert resp.json()["detail"] == (
        "Ce fichier expire bientôt — veuillez le téléverser à nouveau "
        "avant de procéder au paiement."
    )


@pytest.mark.swe("SWE-WRK-001")
async def test_checkout_allowed_with_enough_ttl(monkeypatch: pytest.MonkeyPatch) -> None:
    """A job with plenty of TTL still reaches Stripe for PME_PASS."""
    job = _csv_job(hours_left=10)

    async def _owned(*_: Any, **__: Any) -> Job:
        return job

    async def _stripe(**_: Any) -> str:
        return "https://checkout.stripe.test/s"

    monkeypatch.setattr(billing_module, "get_owned_job", _owned)
    monkeypatch.setattr(billing_module, "create_stripe_checkout_session", _stripe)
    monkeypatch.setattr(settings, "stripe_secret_key", "sk_test_1")
    monkeypatch.setattr(settings, "stripe_price_pme_pass", "price_1")
    resp = await _call(
        fake_db=_FakeAsyncSession(),
        payload=None,
        path="/api/v1/billing/checkout",
        json={"plan": "PME_PASS", "job_id": str(job.id)},
        auth=_auth(tier="NONE"),
        monkeypatch=monkeypatch,
    )
    assert resp.status_code == 200
    assert resp.json() == {"checkout_url": "https://checkout.stripe.test/s"}


@pytest.mark.swe("SWE-WRK-001")
async def test_pme_checkout_rejected_when_pme_or_cabinet_already_active(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """PME_PASS purchase while PME or CABINET is active is refused with 409."""
    monkeypatch.setattr(settings, "stripe_secret_key", "sk_test_1")
    monkeypatch.setattr(settings, "stripe_price_pme_pass", "price_1")
    for tier in ("PME", "CABINET"):
        resp = await _call(
            fake_db=_FakeAsyncSession(),
            payload=None,
            path="/api/v1/billing/checkout",
            json={"plan": "PME_PASS"},
            auth=_auth(tier=tier),
            monkeypatch=monkeypatch,
        )
        assert resp.status_code == 409


@pytest.mark.swe("SWE-WRK-002")
async def test_pme_workspace_can_upgrade_to_cabinet_pass(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """An active PME workspace is allowed to upgrade to CABINET_PASS."""

    async def _stripe(**_: Any) -> str:
        return "https://checkout.stripe.test/cab"

    monkeypatch.setattr(billing_module, "create_stripe_checkout_session", _stripe)
    monkeypatch.setattr(settings, "stripe_secret_key", "sk_test_1")
    monkeypatch.setattr(settings, "stripe_price_cabinet_pass", "price_2")
    resp = await _call(
        fake_db=_FakeAsyncSession(),
        payload=None,
        path="/api/v1/billing/checkout",
        json={"plan": "CABINET_PASS"},
        auth=_auth(tier="PME"),
        monkeypatch=monkeypatch,
    )
    assert resp.status_code == 200
    assert resp.json() == {"checkout_url": "https://checkout.stripe.test/cab"}


@pytest.mark.swe("SWE-WRK-002")
async def test_cabinet_checkout_rejected_when_pack_already_active(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A second CABINET_PASS purchase while one is active is refused with 409."""
    monkeypatch.setattr(settings, "stripe_secret_key", "sk_test_1")
    monkeypatch.setattr(settings, "stripe_price_cabinet_pass", "price_2")
    resp = await _call(
        fake_db=_FakeAsyncSession(),
        payload=None,
        path="/api/v1/billing/checkout",
        json={"plan": "CABINET_PASS"},
        auth=_auth(tier="CABINET"),
        monkeypatch=monkeypatch,
    )
    assert resp.status_code == 409
    assert "Pack Cabinet actif" in resp.json()["detail"]


@pytest.mark.swe("SWE-WRK-002")
async def test_cabinet_checkout_closed_when_configured_end_date_is_past(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Fail-closed: no sale once CABINET_PASS_EXPIRY is less than 30 days away."""
    monkeypatch.setattr(settings, "stripe_secret_key", "sk_test_1")
    monkeypatch.setattr(settings, "stripe_price_cabinet_pass", "price_2")
    monkeypatch.setattr(settings, "cabinet_pass_expiry", "2020-01-01T00:00:00Z")
    resp = await _call(
        fake_db=_FakeAsyncSession(),
        payload=None,
        path="/api/v1/billing/checkout",
        json={"plan": "CABINET_PASS"},
        auth=_auth(tier="NONE"),
        monkeypatch=monkeypatch,
    )
    assert resp.status_code == 503
    assert "plus disponible" in resp.json()["detail"]


@pytest.mark.swe("SWE-WRK-002")
def test_cabinet_expiry_never_earlier_than_thirty_days() -> None:
    """A stale CABINET_PASS_EXPIRY cannot hand a paying customer an already-expired pass."""
    now = datetime(2026, 12, 19, tzinfo=UTC)
    assert resolve_cabinet_pass_expiry("2020-01-01T00:00:00Z", now) == now + timedelta(days=30)
    assert resolve_cabinet_pass_expiry("2027-10-31T23:59:59Z", now) == datetime(
        2027, 10, 31, 23, 59, 59, tzinfo=UTC
    )
    assert is_cabinet_pass_sellable("2027-10-31T23:59:59Z", now)
    assert not is_cabinet_pass_sellable("2027-01-05T00:00:00Z", now)


# ---------------------------------------------------------------------------
# Webhook reliability
# ---------------------------------------------------------------------------


@pytest.mark.swe("SWE-WRK-001")
async def test_webhook_handles_async_payment_succeeded(monkeypatch: pytest.MonkeyPatch) -> None:
    """Delayed payment methods (SEPA) activate PME_PASS and unlock the job."""
    monkeypatch.setattr(settings, "stripe_webhook_secret", "whsec_test")
    ws = Workspace(id=uuid.uuid4(), name="PME", pass_tier="NONE", expires_at=None)
    job = _csv_job(hours_left=20)
    db = _FakeAsyncSession(jobs={job.id: job}, workspaces={ws.id: ws})
    enqueued: list[str] = []

    async def _enqueue(job_id: str) -> None:
        enqueued.append(job_id)

    resp = await _call(
        fake_db=db,
        payload=_event(
            "evt_async_1",
            "checkout.session.async_payment_succeeded",
            {"plan": "PME_PASS", "workspace_id": str(ws.id), "job_id": str(job.id)},
        ),
        path="/api/v1/webhooks/stripe",
        enqueue=_enqueue,
        monkeypatch=monkeypatch,
    )
    assert resp.status_code == 200 and resp.json() == {"status": "ok"}
    assert ws.pass_tier == "PME"
    assert job.is_unlocked is True and job.status == "RUNNING"
    assert enqueued == [str(job.id)]


@pytest.mark.swe("SWE-WRK-001")
async def test_webhook_unpaid_completed_session_is_ignored(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """checkout.session.completed with payment_status=unpaid must not unlock anything."""
    monkeypatch.setattr(settings, "stripe_webhook_secret", "whsec_test")
    ws = Workspace(id=uuid.uuid4(), name="PME", pass_tier="NONE", expires_at=None)
    job = _csv_job(hours_left=20)
    db = _FakeAsyncSession(jobs={job.id: job}, workspaces={ws.id: ws})
    resp = await _call(
        fake_db=db,
        payload=_event(
            "evt_unpaid",
            "checkout.session.completed",
            {"plan": "PME_PASS", "workspace_id": str(ws.id), "job_id": str(job.id)},
            paid=False,
        ),
        path="/api/v1/webhooks/stripe",
        enqueue=lambda _: None,
        monkeypatch=monkeypatch,
    )
    assert resp.json() == {"status": "ignored"}
    assert job.is_unlocked is False


@pytest.mark.swe("SWE-WRK-001")
async def test_webhook_expired_job_is_failed_and_alerts(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """Paid-but-expired job: FAILED (never stuck RUNNING), CRITICAL log, nothing enqueued."""
    monkeypatch.setattr(settings, "stripe_webhook_secret", "whsec_test")
    ws = Workspace(id=uuid.uuid4(), name="PME", pass_tier="NONE", expires_at=None)
    job = _csv_job(hours_left=-1, status="RUNNING")
    db = _FakeAsyncSession(jobs={job.id: job}, workspaces={ws.id: ws})
    enqueued: list[str] = []

    async def _enqueue(job_id: str) -> None:
        enqueued.append(job_id)

    with caplog.at_level(logging.CRITICAL, logger="capfacture"):
        resp = await _call(
            fake_db=db,
            payload=_event(
                "evt_exp_1",
                "checkout.session.completed",
                {"plan": "PME_PASS", "workspace_id": str(ws.id), "job_id": str(job.id)},
            ),
            path="/api/v1/webhooks/stripe",
            enqueue=_enqueue,
            monkeypatch=monkeypatch,
        )
    assert resp.status_code == 200
    assert resp.json() == {"status": "expired_refund_required"}
    assert job.status == "FAILED" and job.is_unlocked is False
    assert enqueued == []
    alert = next(r for r in caplog.records if "EXPIRED_AT_PAYMENT" in r.getMessage())
    assert alert.levelno == logging.CRITICAL
    assert "evt_exp_1" in alert.getMessage() and str(job.id) in alert.getMessage()


@pytest.mark.swe("SWE-WRK-001")
async def test_webhook_missing_job_alerts_without_error(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """A purged job at payment time returns 200 (no Stripe retry storm) with a CRITICAL alert."""
    monkeypatch.setattr(settings, "stripe_webhook_secret", "whsec_test")
    ws = Workspace(id=uuid.uuid4(), name="PME", pass_tier="NONE", expires_at=None)
    missing = uuid.uuid4()
    with caplog.at_level(logging.CRITICAL, logger="capfacture"):
        resp = await _call(
            fake_db=_FakeAsyncSession(workspaces={ws.id: ws}),
            payload=_event(
                "evt_missing",
                "checkout.session.completed",
                {"plan": "PME_PASS", "workspace_id": str(ws.id), "job_id": str(missing)},
            ),
            path="/api/v1/webhooks/stripe",
            enqueue=lambda _: None,
            monkeypatch=monkeypatch,
        )
    assert resp.status_code == 200
    assert any("EXPIRED_AT_PAYMENT" in r.getMessage() for r in caplog.records)


@pytest.mark.swe("SWE-WRK-001")
async def test_webhook_enqueue_failure_rolls_back_event_and_returns_500(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """If deferring fails, the StripeEvent row is deleted and 500 makes Stripe retry cleanly."""
    monkeypatch.setattr(settings, "stripe_webhook_secret", "whsec_test")
    ws = Workspace(id=uuid.uuid4(), name="PME", pass_tier="NONE", expires_at=None)
    job = _csv_job(hours_left=20)
    db = _FakeAsyncSession(jobs={job.id: job}, workspaces={ws.id: ws})
    calls = {"n": 0}

    async def _flaky_enqueue(job_id: str) -> None:
        calls["n"] += 1
        if calls["n"] == 1:
            raise ConnectionError("procrastinate down")

    payload = _event(
        "evt_retry_1",
        "checkout.session.completed",
        {"plan": "PME_PASS", "workspace_id": str(ws.id), "job_id": str(job.id)},
    )
    first = await _call(
        fake_db=db,
        payload=payload,
        path="/api/v1/webhooks/stripe",
        enqueue=_flaky_enqueue,
        monkeypatch=monkeypatch,
    )
    assert first.status_code == 500
    assert "evt_retry_1" not in db.stripe_events  # idempotency row removed

    # Stripe retries the same event: it must be processed, not swallowed as a duplicate.
    second = await _call(
        fake_db=db,
        payload=payload,
        path="/api/v1/webhooks/stripe",
        enqueue=_flaky_enqueue,
        monkeypatch=monkeypatch,
    )
    assert second.status_code == 200 and second.json() == {"status": "ok"}
    assert calls["n"] == 2
    assert isinstance(db.stripe_events["evt_retry_1"], StripeEvent)
    assert job.is_unlocked is True


@pytest.mark.swe("SWE-WRK-002")
async def test_webhook_cabinet_pass_uses_dynamic_expiry(monkeypatch: pytest.MonkeyPatch) -> None:
    """A stale configured end date still grants at least 30 days to the paying cabinet."""
    monkeypatch.setattr(settings, "stripe_webhook_secret", "whsec_test")
    monkeypatch.setattr(settings, "cabinet_pass_expiry", "2020-01-01T00:00:00Z")
    ws = Workspace(id=uuid.uuid4(), name="Cabinet", pass_tier="NONE", expires_at=None)
    db = _FakeAsyncSession(workspaces={ws.id: ws})
    resp = await _call(
        fake_db=db,
        payload=_event(
            "evt_cab_dyn",
            "checkout.session.completed",
            {"plan": "CABINET_PASS", "workspace_id": str(ws.id)},
        ),
        path="/api/v1/webhooks/stripe",
        monkeypatch=monkeypatch,
    )
    assert resp.status_code == 200
    assert ws.pass_tier == "CABINET"
    assert ws.expires_at is not None
    assert ws.expires_at >= datetime.now(UTC) + timedelta(days=29)
