"""Offline unit tests for Stripe Checkout & idempotent webhooks (SWE-WRK-001, SWE-WRK-002)."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx
import pytest
import stripe

from app.api.v1.billing import get_billing_enqueue_fn
from app.config import settings
from app.core.security import ANON_COOKIE_NAME, create_signed_anon_token
from app.db.models import Job, StripeEvent, Workspace
from app.db.session import get_db
from app.main import app


class _FakeScalarResult:
    def __init__(self, item: Any) -> None:
        self._item = item

    def scalar_one_or_none(self) -> Any:
        return self._item


class _FakeAsyncSession:
    """Minimal in-memory async SQLAlchemy session for offline billing unit tests."""

    def __init__(
        self,
        *,
        jobs: dict[uuid.UUID, Job] | None = None,
        workspaces: dict[uuid.UUID, Workspace] | None = None,
        stripe_events: dict[str, StripeEvent] | None = None,
    ) -> None:
        self.jobs = jobs or {}
        self.workspaces = workspaces or {}
        self.stripe_events = stripe_events or {}
        self.committed = False

    async def get(self, model: type[Any], ident: Any) -> Any:
        if model is StripeEvent:
            return self.stripe_events.get(str(ident))
        if model is Job:
            return self.jobs.get(ident)
        if model is Workspace:
            return self.workspaces.get(ident)
        return None

    def add(self, instance: Any) -> None:
        if isinstance(instance, StripeEvent):
            self.stripe_events[instance.event_id] = instance
        elif isinstance(instance, Job):
            self.jobs[instance.id] = instance
        elif isinstance(instance, Workspace):
            self.workspaces[instance.id] = instance

    async def delete(self, instance: Any) -> None:
        if isinstance(instance, StripeEvent):
            self.stripe_events.pop(instance.event_id, None)

    async def flush(self) -> None:
        return None

    async def commit(self) -> None:
        self.committed = True

    async def rollback(self) -> None:
        return None

    async def execute(self, stmt: Any) -> _FakeScalarResult:
        # Used by get_owned_job: return matching job only if tenant filter matches
        return _FakeScalarResult(None)


@pytest.mark.swe("SWE-WRK-001")
async def test_webhook_invalid_signature_returns_400(monkeypatch: pytest.MonkeyPatch) -> None:
    """Missing or invalid Stripe-Signature header must be rejected with HTTP 400."""
    monkeypatch.setattr(settings, "stripe_webhook_secret", "whsec_test")

    def _raise_sig_error(**kwargs: Any) -> Any:
        raise stripe.SignatureVerificationError("bad sig", "t=1,v1=bad")

    monkeypatch.setattr(stripe.Webhook, "construct_event", _raise_sig_error)

    fake_db = _FakeAsyncSession()

    async def _override_db() -> Any:
        yield fake_db

    app.dependency_overrides[get_db] = _override_db
    try:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            resp_missing = await client.post("/api/v1/webhooks/stripe", content=b"{}")
            assert resp_missing.status_code == 400

            resp_bad = await client.post(
                "/api/v1/webhooks/stripe",
                content=b"{}",
                headers={"Stripe-Signature": "t=1,v1=bad"},
            )
            assert resp_bad.status_code == 400
            assert "Signature Stripe invalide" in resp_bad.json()["detail"]
    finally:
        app.dependency_overrides.clear()


@pytest.mark.swe("SWE-WRK-001")
async def test_webhook_sme_unlock_and_idempotent_replay(monkeypatch: pytest.MonkeyPatch) -> None:
    """Valid checkout.session.completed unlocks job & enqueues once; replay is idempotent."""
    monkeypatch.setattr(settings, "stripe_webhook_secret", "whsec_test")

    job_id = uuid.uuid4()
    job = Job(
        id=job_id,
        anon_session_token="tok.sig",
        job_type="CSV_CLEAN",
        status="PARTIAL_FREE",
        is_unlocked=False,
        expires_at=datetime.now(UTC) + timedelta(hours=23),
    )
    fake_db = _FakeAsyncSession(jobs={job_id: job})
    enqueued: list[str] = []

    async def _fake_enqueue(jid: str) -> None:
        enqueued.append(jid)

    async def _override_db() -> Any:
        yield fake_db

    event_payload = {
        "id": "evt_test_sme_1",
        "type": "checkout.session.completed",
        "data": {
            "object": {
                "payment_status": "paid",
                "metadata": {"plan": "SME_UNLOCK", "job_id": str(job_id)},
            }
        },
    }
    monkeypatch.setattr(stripe.Webhook, "construct_event", lambda **kwargs: event_payload)

    app.dependency_overrides[get_db] = _override_db
    app.dependency_overrides[get_billing_enqueue_fn] = lambda: _fake_enqueue
    try:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            resp1 = await client.post(
                "/api/v1/webhooks/stripe",
                content=b"{}",
                headers={"Stripe-Signature": "t=1,v1=ok"},
            )
            assert resp1.status_code == 200
            assert resp1.json() == {"status": "ok"}
            assert job.is_unlocked is True
            assert job.status == "RUNNING"
            assert enqueued == [str(job_id)]
            assert "evt_test_sme_1" in fake_db.stripe_events

            # Replay same event.id -> must be ignored without re-enqueuing
            resp2 = await client.post(
                "/api/v1/webhooks/stripe",
                content=b"{}",
                headers={"Stripe-Signature": "t=1,v1=ok"},
            )
            assert resp2.status_code == 200
            assert resp2.json() == {"status": "duplicate_ignored"}
            assert enqueued == [str(job_id)]
    finally:
        app.dependency_overrides.clear()


@pytest.mark.swe("SWE-WRK-002")
async def test_webhook_cabinet_pass_activates_workspace(monkeypatch: pytest.MonkeyPatch) -> None:
    """Valid CABINET_PASS webhook sets pass_tier='CABINET' and expires_at."""
    monkeypatch.setattr(settings, "stripe_webhook_secret", "whsec_test")
    monkeypatch.setattr(settings, "cabinet_pass_expiry", "2027-10-31T23:59:59Z")

    ws_id = uuid.uuid4()
    workspace = Workspace(id=ws_id, name="Cabinet Test", pass_tier="NONE", expires_at=None)
    fake_db = _FakeAsyncSession(workspaces={ws_id: workspace})

    async def _override_db() -> Any:
        yield fake_db

    event_payload = {
        "id": "evt_test_cab_1",
        "type": "checkout.session.completed",
        "data": {
            "object": {
                "payment_status": "paid",
                "metadata": {"plan": "CABINET_PASS", "workspace_id": str(ws_id)},
            }
        },
    }
    monkeypatch.setattr(stripe.Webhook, "construct_event", lambda **kwargs: event_payload)

    app.dependency_overrides[get_db] = _override_db
    try:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            resp = await client.post(
                "/api/v1/webhooks/stripe",
                content=b"{}",
                headers={"Stripe-Signature": "t=1,v1=ok"},
            )
            assert resp.status_code == 200
            assert resp.json() == {"status": "ok"}
            assert workspace.pass_tier == "CABINET"
            assert workspace.expires_at == datetime(2027, 10, 31, 23, 59, 59, tzinfo=UTC)
    finally:
        app.dependency_overrides.clear()


@pytest.mark.swe("SWE-WRK-001")
@pytest.mark.swe("SWE-SEC-002")
async def test_checkout_cross_tenant_sme_unlock_returns_404(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Cross-tenant SME_UNLOCK checkout attempt returns 404 without calling Stripe."""
    monkeypatch.setattr(settings, "stripe_secret_key", "sk_test_123")
    monkeypatch.setattr(settings, "stripe_price_sme_unlock", "price_sme_123")

    fake_db = _FakeAsyncSession()

    async def _override_db() -> Any:
        yield fake_db

    app.dependency_overrides[get_db] = _override_db
    try:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            client.cookies.set(ANON_COOKIE_NAME, create_signed_anon_token())
            resp = await client.post(
                "/api/v1/billing/checkout",
                json={"plan": "SME_UNLOCK", "job_id": str(uuid.uuid4())},
            )
            assert resp.status_code == 404
    finally:
        app.dependency_overrides.clear()


@pytest.mark.swe("SWE-WRK-002")
async def test_checkout_cabinet_pass_requires_auth_401() -> None:
    """Unauthenticated CABINET_PASS checkout returns 401."""
    fake_db = _FakeAsyncSession()

    async def _override_db() -> Any:
        yield fake_db

    app.dependency_overrides[get_db] = _override_db
    try:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            resp = await client.post(
                "/api/v1/billing/checkout",
                json={"plan": "CABINET_PASS", "job_id": None},
            )
            assert resp.status_code == 401
    finally:
        app.dependency_overrides.clear()
