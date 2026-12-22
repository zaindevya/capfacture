"""Offline unit tests for DELETE /api/v1/jobs/{id} immediate purge (SWE-SEC-001, SWE-SEC-002)."""

from __future__ import annotations

import json
import logging
import uuid
from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx
import pytest

from app.api.v1.jobs import get_s3_client
from app.core.security import ANON_COOKIE_NAME, create_signed_anon_token, get_optional_auth
from app.db.models import AuditReport, CleanRow, Job
from app.db.session import get_db
from app.main import app


class _Scalars:
    def __init__(self, items: list[Any]) -> None:
        self._items = items

    def all(self) -> list[Any]:
        return self._items


class _Result:
    def __init__(self, items: list[Any]) -> None:
        self._items = items

    def scalar_one_or_none(self) -> Any:
        return self._items[0] if self._items else None

    def scalars(self) -> _Scalars:
        return _Scalars(self._items)


class _InMemoryJobDb:
    """Minimal stateful in-memory AsyncSession exercising get_owned_job and purge_job_data."""

    def __init__(
        self,
        *,
        jobs: list[Job] | None = None,
        clean_rows: list[CleanRow] | None = None,
        audit_reports: list[AuditReport] | None = None,
    ) -> None:
        self.jobs: dict[uuid.UUID, Job] = {j.id: j for j in (jobs or [])}
        self.clean_rows: list[CleanRow] = list(clean_rows or [])
        self.audit_reports: list[AuditReport] = list(audit_reports or [])
        self.commits = 0
        self.rollbacks = 0

    async def execute(self, stmt: Any) -> _Result:
        compiled = stmt.compile()
        sql = str(compiled)
        params = compiled.params

        if sql.startswith("DELETE FROM clean_rows"):
            job_id = next(v for v in params.values() if isinstance(v, uuid.UUID))
            self.clean_rows = [r for r in self.clean_rows if r.job_id != job_id]
            return _Result([])

        if sql.startswith("DELETE FROM audit_reports"):
            job_id = next(v for v in params.values() if isinstance(v, uuid.UUID))
            self.audit_reports = [r for r in self.audit_reports if r.job_id != job_id]
            return _Result([])

        if "SELECT audit_reports.report_s3_key" in sql:
            job_id = next(v for v in params.values() if isinstance(v, uuid.UUID))
            keys = [
                r.report_s3_key
                for r in self.audit_reports
                if r.job_id == job_id and r.report_s3_key is not None
            ]
            return _Result(keys)

        if "SELECT clean_rows." in sql:
            job_id = next(v for v in params.values() if isinstance(v, uuid.UUID))
            rows = [r for r in self.clean_rows if r.job_id == job_id]
            return _Result(rows)

        if "SELECT jobs." in sql:
            job_id = next((v for v in params.values() if isinstance(v, uuid.UUID)), None)
            job = self.jobs.get(job_id) if job_id is not None else None
            if job is None:
                return _Result([])
            # Enforce tenant filter from compiled params (anon_session_token or workspace_id).
            str_params = {v for v in params.values() if isinstance(v, str)}
            uuid_params = {v for v in params.values() if isinstance(v, uuid.UUID)}
            if job.workspace_id is not None and job.workspace_id in uuid_params:
                return _Result([job])
            if job.workspace_id is None and job.anon_session_token in str_params:
                return _Result([job])
            return _Result([])

        raise AssertionError(f"Unexpected SQL in _InMemoryJobDb: {sql}")

    async def delete(self, instance: Any) -> None:
        if isinstance(instance, Job):
            self.jobs.pop(instance.id, None)

    async def commit(self) -> None:
        self.commits += 1

    async def rollback(self) -> None:
        self.rollbacks += 1


class _InMemoryS3:
    def __init__(self, initial_keys: set[str] | None = None) -> None:
        self.keys: set[str] = set(initial_keys or set())
        self.deleted_keys: list[str] = []

    async def delete_object(self, key: str, bucket: str | None = None) -> None:
        _ = bucket
        self.deleted_keys.append(key)
        self.keys.discard(key)


def _make_job(*, job_type: str, anon_token: str, input_s3_key: str) -> Job:
    return Job(
        id=uuid.uuid4(),
        workspace_id=None,
        anon_session_token=anon_token,
        job_type=job_type,
        status="COMPLETED",
        progress_pct=100,
        total_rows=1,
        processed_rows=1,
        summary_stats={},
        is_unlocked=True,
        input_s3_key=input_s3_key,
        expires_at=datetime.now(UTC) + timedelta(hours=23),
    )


def _install_overrides(db: _InMemoryJobDb, s3: _InMemoryS3) -> None:
    async def _db_override() -> AsyncIterator[_InMemoryJobDb]:
        yield db

    app.dependency_overrides[get_db] = _db_override
    app.dependency_overrides[get_s3_client] = lambda: s3
    app.dependency_overrides[get_optional_auth] = lambda: None


@pytest.mark.swe("SWE-SEC-001")
@pytest.mark.swe("SWE-SEC-002")
async def test_owner_can_delete_csv_job_and_subsequent_access_returns_404(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Owner deletes a CSV job (200), purging S3 + DB and returning 404 on subsequent calls."""
    owner_token = create_signed_anon_token()
    job = _make_job(
        job_type="CSV_CLEAN",
        anon_token=owner_token,
        input_s3_key="jobs/csv-1/input.csv",
    )
    row = CleanRow(
        job_id=job.id,
        row_index=0,
        matched_siren="356000000",
        raw_data={"raison_sociale": "LA POSTE"},
        enriched_data={"dinum_enriched": True},
        status="VALID",
    )
    db = _InMemoryJobDb(jobs=[job], clean_rows=[row])
    s3 = _InMemoryS3(initial_keys={"jobs/csv-1/input.csv"})

    _install_overrides(db, s3)
    try:
        caplog.set_level(logging.INFO, logger="tierscheck")
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            client.cookies.set(ANON_COOKIE_NAME, owner_token)
            del_resp = await client.delete(f"/api/v1/jobs/{job.id}")
            assert del_resp.status_code == 200
            assert del_resp.json() == {"deleted": True}

            assert s3.deleted_keys == ["jobs/csv-1/input.csv"]
            assert s3.keys == set()
            assert job.id not in db.jobs
            assert db.clean_rows == []
            assert db.commits == 1

            preview_resp = await client.get(f"/api/v1/jobs/{job.id}/preview")
            assert preview_resp.status_code == 404

            second_del_resp = await client.delete(f"/api/v1/jobs/{job.id}")
            assert second_del_resp.status_code == 404
    finally:
        app.dependency_overrides.clear()

    purge_logs = [json.loads(r.message) for r in caplog.records if '"job_purged"' in r.message]
    assert len(purge_logs) == 1
    assert purge_logs[0] == {
        "event": "job_purged",
        "module": "api",
        "job_id": str(job.id),
        "job_type": "CSV_CLEAN",
        "action": "USER_IMMEDIATE_PURGE",
    }


@pytest.mark.swe("SWE-SEC-001")
@pytest.mark.swe("SWE-SEC-002")
async def test_owner_can_delete_pdf_audit_job_with_report_and_missing_s3_tolerance() -> None:
    """Owner deletes a PDF audit job (200), purging raw PDF, report PDF, and audit_reports."""
    owner_token = create_signed_anon_token()
    job = _make_job(
        job_type="PDF_AUDIT",
        anon_token=owner_token,
        input_s3_key="jobs/pdf-1/input.pdf",
    )
    report = AuditReport(
        id=uuid.uuid4(),
        job_id=job.id,
        extracted_json={"invoice_number": "FAC-1"},
        rule_results={"overall_score": 80, "rules": []},
        report_s3_key="jobs/pdf-1/audit_report.pdf",
    )
    db = _InMemoryJobDb(jobs=[job], audit_reports=[report])
    # Only report key present in S3; missing input key is tolerated idempotently.
    s3 = _InMemoryS3(initial_keys={"jobs/pdf-1/audit_report.pdf"})

    _install_overrides(db, s3)
    try:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            client.cookies.set(ANON_COOKIE_NAME, owner_token)
            resp = await client.delete(f"/api/v1/jobs/{job.id}")
            assert resp.status_code == 200
            assert resp.json() == {"deleted": True}
    finally:
        app.dependency_overrides.clear()

    assert set(s3.deleted_keys) == {"jobs/pdf-1/input.pdf", "jobs/pdf-1/audit_report.pdf"}
    assert s3.keys == set()
    assert job.id not in db.jobs
    assert db.audit_reports == []


@pytest.mark.swe("SWE-SEC-002")
async def test_cross_tenant_delete_returns_404_and_preserves_data() -> None:
    """Cross-tenant or unauthenticated DELETE returns 404 without touching S3 or DB."""
    owner_token = create_signed_anon_token()
    attacker_token = create_signed_anon_token()
    job = _make_job(
        job_type="CSV_CLEAN",
        anon_token=owner_token,
        input_s3_key="jobs/csv-2/input.csv",
    )
    row = CleanRow(
        job_id=job.id,
        row_index=0,
        matched_siren="356000000",
        raw_data={},
        enriched_data={},
        status="VALID",
    )
    db = _InMemoryJobDb(jobs=[job], clean_rows=[row])
    s3 = _InMemoryS3(initial_keys={"jobs/csv-2/input.csv"})

    _install_overrides(db, s3)
    try:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            # No cookie
            unauth_resp = await client.delete(f"/api/v1/jobs/{job.id}")
            assert unauth_resp.status_code == 404

            # Different anon_session_token
            client.cookies.set(ANON_COOKIE_NAME, attacker_token)
            cross_resp = await client.delete(f"/api/v1/jobs/{job.id}")
            assert cross_resp.status_code == 404
    finally:
        app.dependency_overrides.clear()

    assert s3.deleted_keys == []
    assert s3.keys == {"jobs/csv-2/input.csv"}
    assert job.id in db.jobs
    assert len(db.clean_rows) == 1


@pytest.mark.swe("SWE-SEC-002")
async def test_cors_allows_delete_preflight_from_frontend_origin() -> None:
    """CORS preflight for DELETE /api/v1/jobs/{id} from FRONTEND_ORIGIN succeeds."""
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        resp = await client.options(
            f"/api/v1/jobs/{uuid.uuid4()}",
            headers={
                "Origin": "http://localhost:3000",
                "Access-Control-Request-Method": "DELETE",
            },
        )
    assert resp.status_code == 200
    assert resp.headers.get("access-control-allow-origin") == "http://localhost:3000"
    assert "DELETE" in (resp.headers.get("access-control-allow-methods") or "")
