"""Offline tests: enrichment worker races, DINUM_UNAVAILABLE retries, stale job recovery."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest

from app.db.models import CleanRow, Job
from app.modules.cleaner.dinum_client import DinumEnrichmentResult
from app.worker.tasks import run_enrich_csv_job, run_recover_stale_jobs

_SIREN = "732829320"  # Luhn-valid


class _Scalars:
    def __init__(self, items: list[Any]) -> None:
        self._items = items

    def all(self) -> list[Any]:
        return self._items


class _Result:
    def __init__(self, items: list[Any]) -> None:
        self._items = items

    def scalars(self) -> _Scalars:
        return _Scalars(self._items)

    def scalar_one(self) -> Any:
        return self._items[0]


class _FakeSession:
    """In-memory async session dispatching on the compiled statement text."""

    def __init__(self, job: Job, rows: list[CleanRow], *, unlock_on_reload: bool = False) -> None:
        self.job = job
        self.rows = rows
        self.unlock_on_reload = unlock_on_reload
        self.reloads = 0
        self.commits = 0

    async def __aenter__(self) -> _FakeSession:
        return self

    async def __aexit__(self, *args: object) -> None:
        return None

    async def get(self, model: type[Any], ident: Any) -> Any:
        return self.job if model is Job and ident == self.job.id else None

    async def execute(self, stmt: Any) -> _Result:
        text = str(stmt)
        if "clean_rows" in text:
            return _Result(self.rows)
        # SELECT ... FROM jobs ... FOR UPDATE (fresh re-read under lock)
        assert "FOR UPDATE" in text
        self.reloads += 1
        if self.unlock_on_reload and self.reloads == 1:
            self.job.is_unlocked = True  # Stripe webhook committed while the free pass ran
        return _Result([self.job])

    async def commit(self) -> None:
        self.commits += 1

    async def rollback(self) -> None:
        return None


def _factory(session: _FakeSession) -> Any:
    return lambda: session


def _job(*, total: int, unlocked: bool = False, status: str = "PENDING") -> Job:
    return Job(
        id=uuid.uuid4(),
        anon_session_token="tok.sig",
        job_type="CSV_CLEAN",
        status=status,
        progress_pct=0,
        total_rows=total,
        processed_rows=0,
        summary_stats={},
        is_unlocked=unlocked,
        expires_at=datetime.now(UTC) + timedelta(hours=20),
    )


def _rows(job: Job, count: int) -> list[CleanRow]:
    return [
        CleanRow(
            job_id=job.id,
            row_index=i,
            matched_siren=_SIREN,
            raw_data={},
            enriched_data={
                "siren": _SIREN,
                "route_to_fuzzy": False,
                "dinum_enriched": False,
                "raw_name": f"ENTREPRISE {i}",
                "flags": [],
            },
            status="PENDING_DINUM",
        )
        for i in range(count)
    ]


class _FakeDinum:
    def __init__(self, unavailable_indexes: set[int] | None = None) -> None:
        self.calls = 0
        self.unavailable_calls = 0
        self._unavailable = unavailable_indexes or set()

    async def enrich_direct(self, *, siren: str, raw_name: str | None = None, **_: Any) -> Any:
        self.calls += 1
        index = int(str(raw_name).rsplit(" ", 1)[-1])
        if index in self._unavailable:
            self.unavailable_calls += 1
            return DinumEnrichmentResult(status="DINUM_UNAVAILABLE", matched_siren=siren)
        return DinumEnrichmentResult(
            status="VALID", matched_siren=siren, raison_sociale=f"SOCIETE {index}"
        )

    async def fuzzy_match(self, **_: Any) -> Any:
        raise AssertionError("fuzzy path not expected")

    async def aclose(self) -> None:
        return None


@pytest.mark.swe("SWE-CLN-005")
async def test_dinum_unavailable_rows_stay_retryable() -> None:
    """DINUM_UNAVAILABLE rows keep dinum_enriched=False so a later pass re-attempts them."""
    job = _job(total=4)
    rows = _rows(job, 4)
    session = _FakeSession(job, rows)
    dinum = _FakeDinum(unavailable_indexes={1, 3})

    await run_enrich_csv_job(str(job.id), session_factory=_factory(session), dinum_client=dinum)  # type: ignore[arg-type]

    flags = [bool((r.enriched_data or {}).get("dinum_enriched")) for r in rows]
    assert flags == [True, False, True, False]
    assert rows[1].status == "DINUM_UNAVAILABLE" and rows[3].status == "DINUM_UNAVAILABLE"
    assert job.status == "COMPLETED"  # <= 100 rows auto-completes & unlocks
    assert job.is_unlocked is True

    # Retry pass only re-attempts the two unavailable rows.
    healthy = _FakeDinum()
    job.status = "RUNNING"
    await run_enrich_csv_job(str(job.id), session_factory=_factory(session), dinum_client=healthy)  # type: ignore[arg-type]
    assert healthy.calls == 2
    assert all((r.enriched_data or {}).get("dinum_enriched") for r in rows)
    assert job.status == "COMPLETED"


@pytest.mark.swe("SWE-CLN-005")
async def test_unavailable_rows_do_not_loop_forever_when_unlocked() -> None:
    """A permanently failing row is attempted once per run (no infinite retry loop)."""
    job = _job(total=3, unlocked=True)
    rows = _rows(job, 3)
    session = _FakeSession(job, rows)
    dinum = _FakeDinum(unavailable_indexes={0})

    await run_enrich_csv_job(str(job.id), session_factory=_factory(session), dinum_client=dinum)  # type: ignore[arg-type]

    assert dinum.calls == 3
    assert job.status == "COMPLETED"
    assert (rows[0].enriched_data or {}).get("dinum_enriched") is False


@pytest.mark.swe("SWE-WRK-001")
async def test_stale_free_run_does_not_overwrite_unlocked_job() -> None:
    """Job unlocked mid-run: the same run enriches rows 100..N and ends COMPLETED."""
    job = _job(total=105)
    rows = _rows(job, 105)
    session = _FakeSession(job, rows, unlock_on_reload=True)
    dinum = _FakeDinum()

    await run_enrich_csv_job(str(job.id), session_factory=_factory(session), dinum_client=dinum)  # type: ignore[arg-type]

    assert job.is_unlocked is True
    assert job.status == "COMPLETED"  # never downgraded to PARTIAL_FREE
    assert job.progress_pct == 100
    assert dinum.calls == 105
    assert all((r.enriched_data or {}).get("dinum_enriched") for r in rows)
    assert session.reloads == 2  # first re-read saw the unlock, second finalized


@pytest.mark.swe("SWE-WRK-001")
async def test_locked_job_still_stops_at_partial_free() -> None:
    """Without unlock and > 100 rows, enrichment stops at the first 100 rows -> PARTIAL_FREE."""
    job = _job(total=105)
    rows = _rows(job, 105)
    session = _FakeSession(job, rows)
    dinum = _FakeDinum()

    await run_enrich_csv_job(str(job.id), session_factory=_factory(session), dinum_client=dinum)  # type: ignore[arg-type]

    assert job.status == "PARTIAL_FREE"
    assert dinum.calls == 100
    assert not any((r.enriched_data or {}).get("dinum_enriched") for r in rows[100:])


# ---------------------------------------------------------------------------
# Stale RUNNING job recovery
# ---------------------------------------------------------------------------


class _StaleSession:
    def __init__(self, jobs: list[Job]) -> None:
        self.jobs = jobs
        self.commits = 0

    async def __aenter__(self) -> _StaleSession:
        return self

    async def __aexit__(self, *args: object) -> None:
        return None

    async def execute(self, stmt: Any) -> _Result:
        assert "jobs.status" in str(stmt) and "updated_at" in str(stmt)
        return _Result(self.jobs)

    async def commit(self) -> None:
        self.commits += 1


@pytest.mark.swe("SWE-WRK-001")
async def test_stale_running_jobs_are_requeued_then_failed() -> None:
    """Stuck RUNNING jobs are re-enqueued up to twice, then marked FAILED."""
    fresh = _job(total=5, unlocked=True, status="RUNNING")
    fresh.summary_stats = {}
    exhausted = _job(total=5, unlocked=True, status="RUNNING")
    exhausted.summary_stats = {"recovery_attempts": 2}
    pdf = _job(total=1, status="RUNNING")
    pdf.job_type = "PDF_AUDIT"
    session = _StaleSession([fresh, exhausted, pdf])
    csv_calls: list[str] = []
    pdf_calls: list[str] = []

    async def _csv(job_id: str) -> None:
        csv_calls.append(job_id)

    async def _pdf(job_id: str) -> None:
        pdf_calls.append(job_id)

    result = await run_recover_stale_jobs(
        session_factory=lambda: session,  # type: ignore[arg-type,return-value]
        enqueue_csv=_csv,
        enqueue_pdf=_pdf,
    )

    assert result == {"requeued": 2, "failed": 1}
    assert csv_calls == [str(fresh.id)] and pdf_calls == [str(pdf.id)]
    assert fresh.status == "RUNNING" and fresh.summary_stats["recovery_attempts"] == 1
    assert exhausted.status == "FAILED"
    assert session.commits == 1


@pytest.mark.swe("SWE-CLN-003")
async def test_worker_tags_computed_tva_as_theoretical_and_skips_siren_siret_mismatch() -> None:
    """Auto-computed TVA is tagged CALCULATED_THEORETICAL (tva_valid=None); mismatch skips DINUM."""
    job = _job(total=2, unlocked=True)
    rows = _rows(job, 2)
    rows[1].status = "SIREN_SIRET_MISMATCH"
    rows[1].matched_siren = None
    session = _FakeSession(job, rows)
    dinum = _FakeDinum()

    await run_enrich_csv_job(str(job.id), session_factory=_factory(session), dinum_client=dinum)  # type: ignore[arg-type]

    assert dinum.calls == 1
    enriched_0 = rows[0].enriched_data or {}
    assert enriched_0["tva_intra"] == "FR44732829320"
    assert enriched_0["tva_valid"] is None
    assert enriched_0["tva_computed"] is True
    assert enriched_0["tva_source"] == "CALCULATED"
    assert enriched_0["tva_status"] == "CALCULATED_THEORETICAL"
    assert rows[1].status == "SIREN_SIRET_MISMATCH"
