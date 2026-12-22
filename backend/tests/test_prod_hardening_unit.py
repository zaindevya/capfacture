"""Offline tests: fail-closed prod config, rate limiting, PDF free-quota, SSE pool usage."""

from __future__ import annotations

import asyncio
import uuid
from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta
from types import TracebackType
from typing import Any

import fitz
import httpx
import pytest
from pydantic import ValidationError

from app.api.v1 import audits as audits_module
from app.api.v1 import jobs as jobs_module
from app.api.v1.audits import get_audit_enqueue_fn, get_s3_client
from app.config import Settings, settings
from app.core.mailer import Mailer, get_mailer
from app.core.rate_limit import SlidingWindowRateLimiter, client_ip
from app.core.security import (
    ANON_COOKIE_NAME,
    AuthContext,
    create_signed_anon_token,
    get_optional_auth,
)
from app.db.models import Job, User, Workspace
from app.db.session import get_db
from app.main import app
from tests.test_hardening import valid_production_kwargs


class _Result:
    def __init__(self, item: Any = None) -> None:
        self._item = item

    def scalar_one_or_none(self) -> Any:
        return self._item

    def scalar_one(self) -> Any:
        return self._item


class _FakeDb:
    """Minimal async session: records adds, answers the quota count from ``used_count``."""

    def __init__(self, *, quota_used: bool = False, used_count: int | None = None) -> None:
        self.used_count = (1 if quota_used else 0) if used_count is None else used_count
        self.quota_probes = 0
        self.added: list[Any] = []
        self.commits = 0

    async def execute(self, stmt: Any) -> _Result:
        self.quota_probes += 1
        return _Result(self.used_count)

    def add(self, instance: Any) -> None:
        if getattr(instance, "id", None) is None and hasattr(instance, "id"):
            instance.id = uuid.uuid4()
        self.added.append(instance)

    def add_all(self, instances: list[Any]) -> None:
        for instance in instances:
            self.add(instance)

    async def flush(self) -> None:
        return None

    async def commit(self) -> None:
        self.commits += 1

    async def rollback(self) -> None:
        return None


class _FakeS3:
    def __init__(self) -> None:
        self.keys: list[str] = []

    async def put_object(self, key: str, data: bytes, content_type: str = "", **_: Any) -> str:
        self.keys.append(key)
        return key


def _pdf_bytes() -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), "Facture FAC-2026-0001")
    data = doc.tobytes()
    doc.close()
    return data


def _auth(*, cabinet: bool = False, tier: str | None = None) -> AuthContext:
    resolved_tier = tier if tier is not None else ("CABINET" if cabinet else "NONE")
    workspace = Workspace(
        id=uuid.uuid4(),
        name="Workspace Test",
        pass_tier=resolved_tier,
        expires_at=(
            datetime.now(UTC) + timedelta(days=90) if resolved_tier in ("PME", "CABINET") else None
        ),
    )
    user = User(id=uuid.uuid4(), workspace_id=workspace.id, email="expert@cabinet.fr")
    return AuthContext(user=user, workspace=workspace)


# ---------------------------------------------------------------------------
# Fail-closed production configuration (P0-4)
# ---------------------------------------------------------------------------


@pytest.mark.swe("SWE-SEC-002")
@pytest.mark.parametrize(
    "override",
    [
        {"llm_provider": "mock"},
        {"gcp_project_id": ""},
        {"s3_access_key": "minioadmin"},
        {"s3_secret_key": "minioadmin_dev_password"},
        {"s3_endpoint_url": "http://localhost:9000"},
        {"stripe_secret_key": ""},
        {"stripe_webhook_secret": ""},
    ],
)
def test_production_fails_closed_on_dev_defaults(override: dict[str, object]) -> None:
    """Mock LLM, MinIO defaults, empty Stripe keys or missing GCP project abort startup."""
    with pytest.raises(ValidationError):
        Settings(**{**valid_production_kwargs(), **override})


@pytest.mark.swe("SWE-SEC-002")
def test_development_keeps_local_defaults() -> None:
    """The fail-closed checks only apply to APP_ENV=production."""
    cfg = Settings(app_env="development")
    assert cfg.llm_provider == "mock"


# ---------------------------------------------------------------------------
# Rate limiter primitives
# ---------------------------------------------------------------------------


@pytest.mark.swe("SWE-SEC-002")
def test_sliding_window_limits_then_recovers() -> None:
    """Hits beyond the cap are refused until the oldest hit leaves the window."""
    now = [1000.0]
    limiter = SlidingWindowRateLimiter(clock=lambda: now[0])
    assert limiter.hit("k", 2, 60) is None
    assert limiter.hit("k", 2, 60) is None
    retry = limiter.hit("k", 2, 60)
    assert retry is not None and retry > 0
    assert limiter.hit("other", 2, 60) is None
    now[0] += 61
    assert limiter.hit("k", 2, 60) is None


@pytest.mark.swe("SWE-SEC-002")
def test_client_ip_uses_rightmost_forwarded_entry() -> None:
    """A spoofed leading X-Forwarded-For entry cannot dodge the limiter."""

    class _Req:
        def __init__(self) -> None:
            self.headers = {"x-forwarded-for": "6.6.6.6, 203.0.113.9"}
            self.client = None

    assert client_ip(_Req()) == "203.0.113.9"  # type: ignore[arg-type]


# ---------------------------------------------------------------------------
# Magic-link rate limiting (P1-5)
# ---------------------------------------------------------------------------


class _FakeMailer(Mailer):
    def __init__(self) -> None:
        self.sent = 0

    async def send(self, message: Any) -> None:
        self.sent += 1


class _MagicLinkDb(_FakeDb):
    async def execute(self, stmt: Any) -> _Result:
        return _Result(None)


async def _post_magic_link(
    client: httpx.AsyncClient, email: str, forwarded_for: str
) -> httpx.Response:
    return await client.post(
        "/api/v1/auth/magic-link",
        json={"email": email},
        headers={"X-Forwarded-For": forwarded_for},
    )


@pytest.mark.swe("SWE-SEC-002")
async def test_magic_link_rate_limited_per_email_and_per_ip(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Magic-link requests answer French 429 beyond the per-email and per-IP caps."""
    monkeypatch.setattr(settings, "rate_limit_enabled", True)
    monkeypatch.setattr(settings, "rate_limit_magic_link_per_email", 2)
    monkeypatch.setattr(settings, "rate_limit_magic_link_per_ip", 4)

    fake_db = _MagicLinkDb()
    mailer = _FakeMailer()

    async def _override_db() -> AsyncIterator[Any]:
        yield fake_db

    app.dependency_overrides[get_db] = _override_db
    app.dependency_overrides[get_mailer] = lambda: mailer
    try:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            assert (
                await _post_magic_link(client, "a@exemple.fr", "198.51.100.1")
            ).status_code == 202
            assert (
                await _post_magic_link(client, "a@exemple.fr", "198.51.100.1")
            ).status_code == 202
            blocked_email = await _post_magic_link(client, "a@exemple.fr", "198.51.100.1")
            assert blocked_email.status_code == 429
            assert "Trop de requêtes" in blocked_email.json()["detail"]
            assert "retry-after" in blocked_email.headers

            # Same IP (3 hits so far incl. the blocked one): 4th allowed, 5th hits the per-IP cap.
            assert (
                await _post_magic_link(client, "b@exemple.fr", "198.51.100.1")
            ).status_code == 202
            assert (
                await _post_magic_link(client, "c@exemple.fr", "198.51.100.1")
            ).status_code == 429
            # A different client IP is unaffected.
            assert (
                await _post_magic_link(client, "d@exemple.fr", "198.51.100.2")
            ).status_code == 202
        assert mailer.sent == 4
    finally:
        app.dependency_overrides.clear()


# ---------------------------------------------------------------------------
# PDF audit free quota + per-IP limit (P0-2)
# ---------------------------------------------------------------------------


async def _post_pdf(client: httpx.AsyncClient) -> httpx.Response:
    return await client.post(
        "/api/v1/jobs/pdf-audit",
        files={"file": ("facture.pdf", _pdf_bytes(), "application/pdf")},
    )


def _install_audit_overrides(
    monkeypatch: pytest.MonkeyPatch, db: _FakeDb, auth: AuthContext | None
) -> list[str]:
    enqueued: list[str] = []

    async def _noop_lock(*_: Any, **__: Any) -> None:
        return None

    async def _fake_enqueue(job_id: str) -> None:
        enqueued.append(job_id)

    async def _override_db() -> AsyncIterator[Any]:
        yield db

    monkeypatch.setattr(audits_module, "_lock_tenant_for_free_quota", _noop_lock)
    app.dependency_overrides[get_db] = _override_db
    app.dependency_overrides[get_s3_client] = lambda: _FakeS3()
    app.dependency_overrides[get_audit_enqueue_fn] = lambda: _fake_enqueue
    app.dependency_overrides[get_optional_auth] = lambda: auth
    return enqueued


@pytest.mark.swe("SWE-WRK-001")
async def test_authenticated_non_cabinet_blocked_on_second_pdf_audit(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A signed-in workspace without Cabinet Pack gets 402 once a live audit job exists."""
    db = _FakeDb(quota_used=True)
    enqueued = _install_audit_overrides(monkeypatch, db, _auth(cabinet=False))
    try:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            resp = await _post_pdf(client)
        assert resp.status_code == 402
        assert "audit PDF gratuit" in resp.json()["detail"]
        assert enqueued == []
        assert not any(isinstance(obj, Job) for obj in db.added)
    finally:
        app.dependency_overrides.clear()


@pytest.mark.swe("SWE-WRK-001")
async def test_authenticated_non_cabinet_first_pdf_audit_allowed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The first audit of a signed-in free workspace is accepted and enqueued."""
    db = _FakeDb(quota_used=False)
    enqueued = _install_audit_overrides(monkeypatch, db, _auth(cabinet=False))
    try:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            resp = await _post_pdf(client)
        assert resp.status_code == 202
        assert len(enqueued) == 1
    finally:
        app.dependency_overrides.clear()


@pytest.mark.swe("SWE-WRK-002")
async def test_active_cabinet_not_limited_on_pdf_audits(monkeypatch: pytest.MonkeyPatch) -> None:
    """An active Cabinet Pack is never quota-checked nor IP rate-limited on PDF audits."""
    monkeypatch.setattr(settings, "rate_limit_enabled", True)
    monkeypatch.setattr(settings, "rate_limit_pdf_audit_per_ip", 1)
    db = _FakeDb(quota_used=True)
    enqueued = _install_audit_overrides(monkeypatch, db, _auth(cabinet=True))
    try:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            assert (await _post_pdf(client)).status_code == 202
            assert (await _post_pdf(client)).status_code == 202
        assert len(enqueued) == 2
        assert db.quota_probes == 0
        assert all(j.is_unlocked for j in db.added if isinstance(j, Job))
    finally:
        app.dependency_overrides.clear()


@pytest.mark.swe("SWE-WRK-001")
async def test_pdf_audit_rate_limited_per_ip_for_non_cabinet(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Dropping the session cookie cannot bypass the per-IP cap: 429 with French message."""
    monkeypatch.setattr(settings, "rate_limit_enabled", True)
    monkeypatch.setattr(settings, "rate_limit_pdf_audit_per_ip", 2)
    db = _FakeDb(quota_used=False)
    _install_audit_overrides(monkeypatch, db, None)
    try:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            for _ in range(2):
                client.cookies.clear()  # fresh anonymous identity each time
                assert (await _post_pdf(client)).status_code == 202
            client.cookies.clear()
            resp = await _post_pdf(client)
        assert resp.status_code == 429
        assert "Trop de requêtes" in resp.json()["detail"]
    finally:
        app.dependency_overrides.clear()


@pytest.mark.swe("SWE-WRK-001")
async def test_enqueue_failure_marks_job_failed_and_returns_503(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A broken job queue must not leave a PENDING job that burns the free quota."""
    db = _FakeDb()
    _install_audit_overrides(monkeypatch, db, _auth(cabinet=True))

    async def _boom(job_id: str) -> None:
        raise RuntimeError("queue down")

    app.dependency_overrides[get_audit_enqueue_fn] = lambda: _boom
    try:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            resp = await _post_pdf(client)
        assert resp.status_code == 503
        jobs = [o for o in db.added if isinstance(o, Job)]
        assert jobs and jobs[0].status == "FAILED"
    finally:
        app.dependency_overrides.clear()


# ---------------------------------------------------------------------------
# SSE: no DB session held while sleeping (P1-8)
# ---------------------------------------------------------------------------


class _SseSession:
    open_sessions = 0
    opened_total = 0

    def __init__(self, job: Job) -> None:
        self._job = job

    async def __aenter__(self) -> _SseSession:
        _SseSession.open_sessions += 1
        _SseSession.opened_total += 1
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        _SseSession.open_sessions -= 1

    async def execute(self, stmt: Any) -> _Result:
        return _Result(self._job)


@pytest.mark.swe("SWE-NFR-001")
async def test_sse_stream_releases_db_session_before_sleeping(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Every poll tick closes its session before sleeping; none is held across the stream."""
    token = create_signed_anon_token()
    job = Job(
        id=uuid.uuid4(),
        anon_session_token=token,
        job_type="CSV_CLEAN",
        status="RUNNING",
        progress_pct=10,
        total_rows=100,
        processed_rows=10,
        expires_at=datetime.now(UTC) + timedelta(hours=1),
    )
    _SseSession.open_sessions = 0
    _SseSession.opened_total = 0
    monkeypatch.setattr(jobs_module, "async_session_factory", lambda: _SseSession(job))

    sleeps_with_open_session: list[int] = []
    real_sleep = asyncio.sleep

    async def _fake_sleep(delay: float) -> None:
        sleeps_with_open_session.append(_SseSession.open_sessions)
        job.status = "COMPLETED" if len(sleeps_with_open_session) >= 2 else "RUNNING"
        await real_sleep(0)

    monkeypatch.setattr(jobs_module.asyncio, "sleep", _fake_sleep)
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        client.cookies.set(ANON_COOKIE_NAME, token)
        resp = await client.get(f"/api/v1/jobs/{job.id}/events")

    assert resp.status_code == 200
    assert '"status": "COMPLETED"' in resp.text
    assert sleeps_with_open_session and set(sleeps_with_open_session) == {0}
    assert _SseSession.open_sessions == 0
    assert _SseSession.opened_total >= 4  # upfront check + one session per tick


# ---------------------------------------------------------------------------
# Expired Cabinet Pack PDF quota, CSV/Factur-X rate limits, line cap, schema init
# ---------------------------------------------------------------------------


@pytest.mark.swe("SWE-WRK-001")
async def test_expired_cabinet_workspace_blocked_on_second_pdf_audit(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """An expired Cabinet Pack falls back to the 1-free-PDF-audit cap (HTTP 402)."""
    workspace = Workspace(
        id=uuid.uuid4(),
        name="Cabinet Expiré",
        pass_tier="CABINET",
        expires_at=datetime.now(UTC) - timedelta(days=1),
    )
    expired_auth = AuthContext(
        user=User(id=uuid.uuid4(), workspace_id=workspace.id, email="old@cabinet.fr"),
        workspace=workspace,
    )
    db = _FakeDb(quota_used=True)
    _install_audit_overrides(monkeypatch, db, expired_auth)
    try:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            resp = await _post_pdf(client)
        assert resp.status_code == 402
        assert "audit PDF gratuit" in resp.json()["detail"]
    finally:
        app.dependency_overrides.clear()


@pytest.mark.swe("SWE-SEC-002")
async def test_csv_and_facturx_upload_rate_limits_return_429(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """POST /jobs/csv and POST /facturx/* enforce per-IP rate limits with French 429."""
    monkeypatch.setattr(settings, "rate_limit_enabled", True)
    monkeypatch.setattr(settings, "rate_limit_free_csv_per_ip", 1)
    monkeypatch.setattr(settings, "rate_limit_upload_per_ip", 1)

    db = _FakeDb()

    async def _override_db() -> AsyncIterator[Any]:
        yield db

    app.dependency_overrides[get_db] = _override_db
    app.dependency_overrides[get_optional_auth] = lambda: None
    try:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            # First hit consumes the 1-request budget (validation fails 400/422, that's fine).
            r1 = await client.post(
                "/api/v1/jobs/csv",
                files={"file": ("empty.csv", b"", "text/csv")},
                headers={"X-Forwarded-For": "203.0.113.42"},
            )
            assert r1.status_code != 429
            r2 = await client.post(
                "/api/v1/jobs/csv",
                files={"file": ("empty.csv", b"", "text/csv")},
                headers={"X-Forwarded-For": "203.0.113.42"},
            )
            assert r2.status_code == 429
            assert "Trop de requêtes" in r2.json()["detail"]

            f1 = await client.post(
                "/api/v1/facturx/validate",
                files={"file": ("empty.xml", b"", "application/xml")},
                headers={"X-Forwarded-For": "203.0.113.43"},
            )
            assert f1.status_code != 429
            f2 = await client.post(
                "/api/v1/facturx/validate",
                files={"file": ("empty.xml", b"", "application/xml")},
                headers={"X-Forwarded-For": "203.0.113.43"},
            )
            assert f2.status_code == 429
            assert "Trop de requêtes" in f2.json()["detail"]
    finally:
        app.dependency_overrides.clear()


@pytest.mark.swe("SWE-FTX-001")
async def test_facturx_generate_rejects_more_than_500_lines() -> None:
    """Factur-X generator enforces max_length=500 on invoice lines with a French 422."""
    line = {
        "description": "Prestation",
        "quantity": "1",
        "unit_price_ht": "10.00",
        "vat_rate": "20",
    }
    payload = {
        "invoice_number": "FAC-2026-501",
        "issue_date": "2026-12-19",
        "due_date": "2027-01-18",
        "operation_nature": "prestation_services",
        "seller": {
            "name": "VENDEUR SAS",
            "siren": "732829320",
            "address": {"line1": "1 Rue A", "postal_code": "75001", "city": "Paris"},
        },
        "buyer": {
            "name": "ACHETEUR SAS",
            "siren": "552032534",
            "address": {"line1": "2 Rue B", "postal_code": "69001", "city": "Lyon"},
        },
        "lines": [line] * 501,
    }
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        resp = await client.post("/api/v1/facturx/generate", json=payload)
    assert resp.status_code == 422
    assert "500" in resp.json()["detail"]


@pytest.mark.swe("SWE-NFR-001")
async def test_ensure_procrastinate_schema_is_idempotent(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Schema init applies once when procrastinate_jobs is absent and skips when present."""
    from app.worker import app as worker_app_module

    state = {"present": False, "applied": 0}

    class _FakeConnector:
        async def execute_query_one_async(self, query: str) -> dict[str, bool]:
            assert "procrastinate_jobs" in query
            return {"present": state["present"]}

    class _FakeSchemaManager:
        async def apply_schema_async(self) -> None:
            state["applied"] += 1
            state["present"] = True

    class _FakeApp:
        connector = _FakeConnector()
        schema_manager = _FakeSchemaManager()

        def open_async(self) -> _FakeApp:
            return self

        async def __aenter__(self) -> _FakeApp:
            return self

        async def __aexit__(self, *args: object) -> None:
            return None

    monkeypatch.setattr(worker_app_module, "procrastinate_app", _FakeApp())
    assert await worker_app_module.ensure_procrastinate_schema() is True
    assert await worker_app_module.ensure_procrastinate_schema() is False
    assert state["applied"] == 1


# ---------------------------------------------------------------------------
# 3-Tier Pricing Quotas: Gratuit TPE (<= 100 rows), Pass PME (10 PDFs), Cabinet
# ---------------------------------------------------------------------------


def _csv_bytes(row_count: int) -> bytes:
    lines = ["raison_sociale;siren"]
    for i in range(row_count):
        lines.append(f"ENTREPRISE {i};732829320")
    return ("\n".join(lines) + "\n").encode("utf-8")


@pytest.mark.swe("SWE-WRK-001")
@pytest.mark.parametrize(
    ("row_count", "tier", "expected_unlocked"),
    [
        (100, None, True),
        (101, None, False),
        (101, "PME", True),
        (101, "CABINET", True),
    ],
)
async def test_csv_upload_auto_unlock_by_row_count_and_tier(
    row_count: int,
    tier: str | None,
    expected_unlocked: bool,
) -> None:
    """<= 100 rows auto-unlocks for free; > 100 rows requires active PME or CABINET."""
    db = _FakeDb()
    enqueued: list[str] = []

    async def _override_db() -> AsyncIterator[Any]:
        yield db

    async def _fake_enqueue(job_id: str) -> None:
        enqueued.append(job_id)

    app.dependency_overrides[get_db] = _override_db
    app.dependency_overrides[jobs_module.get_s3_client] = lambda: _FakeS3()
    app.dependency_overrides[jobs_module.get_enqueue_fn] = lambda: _fake_enqueue
    app.dependency_overrides[get_optional_auth] = lambda: _auth(tier=tier) if tier else None
    try:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            resp = await client.post(
                "/api/v1/jobs/csv",
                files={"file": ("clients.csv", _csv_bytes(row_count), "text/csv")},
            )
        assert resp.status_code == 202
        jobs = [o for o in db.added if isinstance(o, Job)]
        assert len(jobs) == 1
        assert jobs[0].is_unlocked is expected_unlocked
        assert len(enqueued) == 1
    finally:
        app.dependency_overrides.clear()


@pytest.mark.swe("SWE-WRK-001")
async def test_pme_pdf_audit_allowed_up_to_10_and_blocked_on_11th(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Active PME workspace can run 10 PDF audits and gets 402 on the 11th."""
    db_ok = _FakeDb(used_count=9)
    enqueued = _install_audit_overrides(monkeypatch, db_ok, _auth(tier="PME"))
    try:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            resp_ok = await _post_pdf(client)
        assert resp_ok.status_code == 202
        assert len(enqueued) == 1
    finally:
        app.dependency_overrides.clear()

    db_full = _FakeDb(used_count=10)
    enqueued_full = _install_audit_overrides(monkeypatch, db_full, _auth(tier="PME"))
    try:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            resp_blocked = await _post_pdf(client)
        assert resp_blocked.status_code == 402
        assert "10 audits PDF" in resp_blocked.json()["detail"]
        assert enqueued_full == []
    finally:
        app.dependency_overrides.clear()


@pytest.mark.swe("SWE-WRK-002")
async def test_pme_workspace_blocked_from_cabinet_only_endpoints() -> None:
    """Active PME workspace receives 403 on Cabinet-only folder & branding endpoints."""
    db = _FakeDb()

    async def _override_db() -> AsyncIterator[Any]:
        yield db

    app.dependency_overrides[get_db] = _override_db
    app.dependency_overrides[get_optional_auth] = lambda: _auth(tier="PME")
    try:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            r_list = await client.get("/api/v1/folders")
            r_create = await client.post("/api/v1/folders", json={"company_name": "Client SAS"})
            r_brand = await client.post(
                "/api/v1/workspace/branding",
                files={"file": ("logo.png", b"\x89PNG\r\n\x1a\nfake", "image/png")},
            )
        assert r_list.status_code == 403
        assert r_create.status_code == 403
        assert r_brand.status_code == 403
    finally:
        app.dependency_overrides.clear()


@pytest.mark.swe("SWE-WRK-001")
async def test_with_procrastinate_app_reuses_open_pool(monkeypatch: pytest.MonkeyPatch) -> None:
    """with_procrastinate_app skips open_async() when the connector pool is already open."""
    from contextlib import asynccontextmanager

    from app.worker import app as worker_app

    open_calls = 0

    @asynccontextmanager
    async def _fake_open_async() -> AsyncIterator[None]:
        nonlocal open_calls
        open_calls += 1
        yield

    monkeypatch.setattr(worker_app.procrastinate_app, "open_async", _fake_open_async)

    async def _return_ok() -> str:
        return "ok"

    # When pool is open, open_async() must not be called.
    monkeypatch.setattr(worker_app.procrastinate_app.connector, "_async_pool", object())
    assert await worker_app.with_procrastinate_app(_return_ok) == "ok"
    assert open_calls == 0

    # When pool is closed (None -> AppNotOpen), open_async() is used transiently.
    monkeypatch.setattr(worker_app.procrastinate_app.connector, "_async_pool", None)
    assert await worker_app.with_procrastinate_app(_return_ok) == "ok"
    assert open_calls == 1
