"""Integration tests for M1/M2 API, Postgres 16, MinIO, Procrastinate worker, and 24h purge."""

from __future__ import annotations

import io
import uuid
import zipfile
from collections.abc import AsyncGenerator
from datetime import UTC, datetime, timedelta

import httpx
import pytest
import respx
from httpx import ASGITransport
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.api.v1.jobs import get_enqueue_fn, get_session_factory
from app.config import settings
from app.core.security import ANON_COOKIE_NAME, create_signed_anon_token
from app.db.models import CleanRow, Job
from app.db.session import get_db
from app.main import app
from app.modules.cleaner.dinum_client import AIMDRateLimiter, DinumClient, PostgresSireneCacheStore
from app.storage.s3 import S3StorageClient
from app.worker.tasks import run_enrich_csv_job, run_purge_expired_data

pytestmark = pytest.mark.integration


def _build_20_row_csv() -> bytes:
    lines = ["siren;raison_sociale;adresse;code_postal;tva"]
    for i in range(18):
        lines.append(f"732829320;BOULANGERIE {i};10 RUE TEST;75011;")
    # Row 18: closed entity SIREN (valid Luhn 552032534)
    lines.append("552032534;ANCIENNE SOCIETE;5 RUE FERMEE;69001;")
    # Row 19: approximate scientific notation
    lines.append("7,32829E+13;BOULANGERIE APPROX;20 RUE TEST;75011;")
    return "\n".join(lines).encode("utf-8")


@pytest.fixture
async def db_session_factory() -> AsyncGenerator[async_sessionmaker[AsyncSession], None]:
    await S3StorageClient().ensure_bucket_exists(apply_24h_lifecycle=True)
    engine = create_async_engine(settings.database_url, poolclass=NullPool)
    factory = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)
    yield factory
    await engine.dispose()


@pytest.mark.swe("SWE-CLN-004")
@pytest.mark.swe("SWE-WRK-001")
@pytest.mark.swe("SWE-NFR-002")
@pytest.mark.swe("SWE-ANN-001")
@pytest.mark.swe("SWE-ANN-002")
@pytest.mark.swe("SWE-SEC-001")
@pytest.mark.swe("SWE-SEC-002")
async def test_full_m1_m2_lifecycle_and_purge(
    db_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    """End-to-end M1/M2 flow: upload -> PARTIAL_FREE -> unlock -> COMPLETED -> export -> purge."""
    enqueued_jobs: list[str] = []

    async def fake_enqueue(job_id: str) -> None:
        enqueued_jobs.append(job_id)

    async def override_get_db() -> AsyncGenerator[AsyncSession, None]:
        async with db_session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_session_factory] = lambda: db_session_factory
    app.dependency_overrides[get_enqueue_fn] = lambda: fake_enqueue

    try:
        async with httpx.AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://testserver",
        ) as api:
            # 1. Health check
            health_resp = await api.get("/health")
            assert health_resp.status_code == 200
            assert health_resp.json()["database"] == "ok"

            # 2. Upload 20-row CSV -> 202 + signed cookie + MinIO object
            csv_bytes = _build_20_row_csv()
            upload_resp = await api.post(
                "/api/v1/jobs/csv",
                files={"file": ("clients.csv", csv_bytes, "text/csv")},
            )
            assert upload_resp.status_code == 202
            job_id = upload_resp.json()["job_id"]
            assert enqueued_jobs == [job_id]
            assert ANON_COOKIE_NAME in api.cookies

            # 3. Run worker while locked (is_unlocked=False) -> PARTIAL_FREE (rows 0..14 only)
            with respx.mock(base_url=settings.dinum_base_url) as mock:
                mock.get("/search").mock(
                    side_effect=lambda req: (
                        httpx.Response(
                            200,
                            json={
                                "results": [
                                    {
                                        "siren": "552032534",
                                        "nom_complet": "ANCIENNE SOCIETE",
                                        "etat_administratif": "C",
                                        "statut_diffusion": "O",
                                        "siege": {
                                            "siret": "55203253400011",
                                            "code_postal": "69001",
                                        },
                                    }
                                ]
                            },
                        )
                        if "552032534" in str(req.url)
                        else httpx.Response(
                            200,
                            json={
                                "results": [
                                    {
                                        "siren": "732829320",
                                        "nom_complet": "BOULANGERIE OFFICIELLE SAS",
                                        "etat_administratif": "A",
                                        "statut_diffusion": "O",
                                        "siege": {
                                            "siret": "73282932000074",
                                            "adresse": "10 RUE OFFICIELLE 75011 PARIS",
                                            "code_postal": "75011",
                                            "etat_administratif": "A",
                                        },
                                    }
                                ]
                            },
                        )
                    )
                )

                async with (
                    db_session_factory() as worker_db,
                    httpx.AsyncClient(base_url=settings.dinum_base_url) as dinum_http,
                ):
                    client = DinumClient(
                        cache=PostgresSireneCacheStore(worker_db),
                        http_client=dinum_http,
                        limiter=AIMDRateLimiter(rate=50.0, max_rate=50.0),
                    )
                    await run_enrich_csv_job(
                        job_id,
                        session_factory=db_session_factory,
                        dinum_client=client,
                    )

                # Verify APPROXIMATE_SIRET was never queried directly by SIREN/SIRET
                assert all("73282900000000" not in str(call.request.url) for call in mock.calls)

                # 4. SSE /events emits PARTIAL_FREE
                sse_resp = await api.get(f"/api/v1/jobs/{job_id}/events")
                assert sse_resp.status_code == 200
                assert '"status": "PARTIAL_FREE"' in sse_resp.text

                # 5. Preview strictly capped to 15 rows while locked
                prev_resp = await api.get(f"/api/v1/jobs/{job_id}/preview")
                assert prev_resp.status_code == 200
                prev_data = prev_resp.json()
                assert prev_data["status"] == "PARTIAL_FREE"
                assert prev_data["total"] == 20
                assert prev_data["is_unlocked"] is False
                assert len(prev_data["rows"]) == 15

                # Verify rows 15..19 remain untouched (dinum_enriched is False)
                async with db_session_factory() as session:
                    untouched = (
                        (
                            await session.execute(
                                select(CleanRow)
                                .where(
                                    CleanRow.job_id == uuid.UUID(job_id), CleanRow.row_index >= 15
                                )
                                .order_by(CleanRow.row_index)
                            )
                        )
                        .scalars()
                        .all()
                    )
                    assert len(untouched) == 5
                    assert all(not (r.enriched_data or {}).get("dinum_enriched") for r in untouched)

                # 6. Export & Annuaire import blocked with 402 while locked
                assert (
                    await api.get(f"/api/v1/jobs/{job_id}/export?format=csv")
                ).status_code == 402
                assert (
                    await api.post(
                        f"/api/v1/jobs/{job_id}/annuaire-import",
                        files={"file": ("res.csv", b"siren;statut\n732829320;OK\n", "text/csv")},
                    )
                ).status_code == 402

                # 7. Unlock job in DB and resume worker -> COMPLETED (all 20 rows)
                async with db_session_factory() as session:
                    await session.execute(
                        update(Job).where(Job.id == uuid.UUID(job_id)).values(is_unlocked=True)
                    )
                    await session.commit()

                async with (
                    db_session_factory() as worker_db,
                    httpx.AsyncClient(base_url=settings.dinum_base_url) as dinum_http,
                ):
                    client = DinumClient(
                        cache=PostgresSireneCacheStore(worker_db),
                        http_client=dinum_http,
                        limiter=AIMDRateLimiter(rate=50.0, max_rate=50.0),
                    )
                    await run_enrich_csv_job(
                        job_id,
                        session_factory=db_session_factory,
                        dinum_client=client,
                    )

                # Verify APPROXIMATE_SIRET was never queried directly by SIREN/SIRET
                assert all("73282900000000" not in str(call.request.url) for call in mock.calls)

            # 8. Export CSV, XLSX, and Annuaire ZIP
            csv_exp = await api.get(f"/api/v1/jobs/{job_id}/export?format=csv")
            assert csv_exp.status_code == 200
            assert "BOULANGERIE OFFICIELLE SAS" in csv_exp.text

            xlsx_exp = await api.get(f"/api/v1/jobs/{job_id}/export?format=xlsx")
            assert xlsx_exp.status_code == 200
            assert xlsx_exp.content[:2] == b"PK"

            zip_exp = await api.get(f"/api/v1/jobs/{job_id}/export?format=annuaire_txt")
            assert zip_exp.status_code == 200
            with zipfile.ZipFile(io.BytesIO(zip_exp.content)) as zf:
                txt = zf.read("annuaire_part_1.txt").decode("utf-8")
                assert "732829320" in txt
                assert "552032534" not in txt  # CLOSED_ENTITY excluded

            # 9. Annuaire import: missing SIREN column -> 400; valid -> 200
            bad_imp = await api.post(
                f"/api/v1/jobs/{job_id}/annuaire-import",
                files={"file": ("bad.csv", b"nom;statut\nTEST;OK\n", "text/csv")},
            )
            assert bad_imp.status_code == 400

            ok_imp = await api.post(
                f"/api/v1/jobs/{job_id}/annuaire-import",
                files={
                    "file": (
                        "chorus.csv",
                        b"siren;statut;routing_id\n732829320;ACTIVE;PA-001\n",
                        "text/csv",
                    )
                },
            )
            assert ok_imp.status_code == 200
            assert ok_imp.json()["matched"] >= 18

            # 10. Cross-tenant access -> 404
            other_cookie = create_signed_anon_token()
            cross_resp = await api.get(
                f"/api/v1/jobs/{job_id}/preview",
                cookies={ANON_COOKIE_NAME: other_cookie},
            )
            assert cross_resp.status_code == 404

            # 11. Expired job -> 410 Gone
            async with db_session_factory() as session:
                await session.execute(
                    update(Job)
                    .where(Job.id == uuid.UUID(job_id))
                    .values(expires_at=datetime.now(UTC) - timedelta(minutes=5))
                )
                await session.commit()

            exp_resp = await api.get(f"/api/v1/jobs/{job_id}/preview")
            assert exp_resp.status_code == 410
            assert exp_resp.json()["detail"] == "Ce fichier a expiré (purge RGPD 24h)."

            # 12. Hourly purge deletes MinIO object + Postgres rows
            purge_stats = await run_purge_expired_data(
                session_factory=db_session_factory,
                s3_client=S3StorageClient(),
            )
            assert purge_stats["purged_jobs"] >= 1

            async with db_session_factory() as session:
                assert await session.get(Job, uuid.UUID(job_id)) is None
                remaining = (
                    (
                        await session.execute(
                            select(CleanRow).where(CleanRow.job_id == uuid.UUID(job_id))
                        )
                    )
                    .scalars()
                    .all()
                )
                assert remaining == []

            # 13. Purge idempotency: missing S3 object (404) still deletes DB job;
            # non-404 S3 error skips DB delete for that job.
            class FailingS3Client(S3StorageClient):
                async def delete_object(self, key: str, bucket: str | None = None) -> None:
                    raise RuntimeError("S3 outage")

            async with db_session_factory() as session:
                expired_job = Job(
                    anon_session_token=create_signed_anon_token(),
                    job_type="CSV_CLEAN",
                    status="COMPLETED",
                    input_s3_key="jobs/nonexistent/input.csv",
                    expires_at=datetime.now(UTC) - timedelta(minutes=10),
                )
                session.add(expired_job)
                await session.commit()
                expired_id = expired_job.id

            skip_stats = await run_purge_expired_data(
                session_factory=db_session_factory,
                s3_client=FailingS3Client(),
            )
            assert skip_stats["skipped_jobs"] >= 1
            async with db_session_factory() as session:
                assert await session.get(Job, expired_id) is not None

            ok_stats = await run_purge_expired_data(
                session_factory=db_session_factory,
                s3_client=S3StorageClient(),
            )
            assert ok_stats["purged_jobs"] >= 1
            async with db_session_factory() as session:
                assert await session.get(Job, expired_id) is None
    finally:
        app.dependency_overrides.clear()
