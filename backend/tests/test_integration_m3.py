"""Integration tests for M3 PDF Compliance Auditor against Postgres 16 + MinIO."""

from __future__ import annotations

import io
import uuid
from collections.abc import AsyncGenerator
from datetime import UTC, datetime, timedelta

import fitz
import httpx
import pytest
from httpx import ASGITransport
from PIL import Image
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.api.v1.audits import get_audit_enqueue_fn
from app.config import settings
from app.core.security import ACCESS_COOKIE_NAME, ANON_COOKIE_NAME, create_access_token
from app.db.models import AuditReport, ClientFolder, Job, User, Workspace
from app.db.session import get_db
from app.main import app
from app.modules.auditor.extractor import MockInvoiceExtractor
from app.storage.s3 import S3StorageClient
from app.worker.tasks import run_audit_pdf_job, run_purge_expired_data

pytestmark = pytest.mark.integration


def _make_digital_invoice_pdf() -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    text = (
        "Facture N° FAC-2026-501\n"
        "Date d'émission : 2026-12-15\n"
        "Date limite de paiement : 2027-01-15\n"
        "Prestataire SIREN : 732829320\n"
        "Client SIREN : 552032534\n"
        "Adresse de facturation : 10 Rue de la Paix, 75002 Paris\n"
        "Prestation de services\n"
        "Total HT : 1000.00\n"
        "Total TVA : 200.00\n"
        "Total TTC : 1200.00\n"
        "Pénalités de retard : 3 fois le taux légal.\n"
        "Indemnité forfaitaire pour frais de recouvrement : 40 €.\n"
    )
    page.insert_text((72, 72), text, fontsize=11)
    return doc.tobytes()


def _make_png_logo() -> bytes:
    img = Image.new("RGB", (100, 40), color=(30, 58, 138))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


@pytest.fixture
async def db_session_factory() -> AsyncGenerator[async_sessionmaker[AsyncSession], None]:
    await S3StorageClient().ensure_bucket_exists(apply_24h_lifecycle=True)
    engine = create_async_engine(settings.database_url, poolclass=NullPool)
    factory = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)
    yield factory
    await engine.dispose()


@pytest.mark.swe("SWE-AUD-001")
@pytest.mark.swe("SWE-AUD-002")
@pytest.mark.swe("SWE-WRK-001")
@pytest.mark.swe("SWE-WRK-002")
@pytest.mark.swe("SWE-SEC-001")
@pytest.mark.swe("SWE-SEC-002")
async def test_full_m3_pdf_audit_lifecycle_gating_whitelabel_and_purge(
    db_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    """End-to-end M3 flow: upload, worker, report, 402 limit, 404, cabinet, 410/purge."""
    enqueued_jobs: list[str] = []

    async def fake_enqueue(job_id: str) -> None:
        enqueued_jobs.append(job_id)

    async def override_get_db() -> AsyncGenerator[AsyncSession, None]:
        async with db_session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_audit_enqueue_fn] = lambda: fake_enqueue

    try:
        pdf_bytes = _make_digital_invoice_pdf()

        # 1. Anonymous user: first PDF audit succeeds (202)
        async with httpx.AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://testserver",
        ) as anon_api:
            resp1 = await anon_api.post(
                "/api/v1/jobs/pdf-audit",
                files={"file": ("facture.pdf", pdf_bytes, "application/pdf")},
            )
            assert resp1.status_code == 202
            job_id = resp1.json()["job_id"]
            assert enqueued_jobs == [job_id]
            assert ANON_COOKIE_NAME in anon_api.cookies

            # 2. Second anonymous PDF audit is blocked with 402
            resp2 = await anon_api.post(
                "/api/v1/jobs/pdf-audit",
                files={"file": ("facture2.pdf", pdf_bytes, "application/pdf")},
            )
            assert resp2.status_code == 402

            # 3. Run worker
            await run_audit_pdf_job(
                job_id,
                session_factory=db_session_factory,
                extractor=MockInvoiceExtractor(),
            )

            # 4. Fetch audit JSON + PDF report
            audit_resp = await anon_api.get(f"/api/v1/jobs/{job_id}/audit")
            assert audit_resp.status_code == 200
            audit_data = audit_resp.json()
            assert audit_data["status"] == "COMPLETED"
            assert audit_data["report_ready"] is True
            assert audit_data["overall_score"] is not None

            report_resp = await anon_api.get(f"/api/v1/jobs/{job_id}/audit/report")
            assert report_resp.status_code == 200
            assert report_resp.headers["content-type"] == "application/pdf"
            assert report_resp.content.startswith(b"%PDF-")

            # 5. Cross-tenant access returns 404
            async with httpx.AsyncClient(
                transport=ASGITransport(app=app),
                base_url="http://testserver",
            ) as other_api:
                other_resp = await other_api.get(f"/api/v1/jobs/{job_id}/audit")
                assert other_resp.status_code == 404

            # 6. Expire job -> 410 Gone -> purge deletes S3 + DB rows
            async with db_session_factory() as db:
                await db.execute(
                    update(Job)
                    .where(Job.id == uuid.UUID(job_id))
                    .values(expires_at=datetime.now(UTC) - timedelta(minutes=5))
                )
                await db.commit()

            expired_resp = await anon_api.get(f"/api/v1/jobs/{job_id}/audit")
            assert expired_resp.status_code == 410

            await run_purge_expired_data(session_factory=db_session_factory)

            async with db_session_factory() as db:
                assert await db.get(Job, uuid.UUID(job_id)) is None
                ar = (
                    await db.execute(
                        select(AuditReport).where(AuditReport.job_id == uuid.UUID(job_id))
                    )
                ).scalar_one_or_none()
                assert ar is None

        # 7. Active Cabinet workspace: unrestricted + white-labeled PDF report
        async with db_session_factory() as db:
            ws = Workspace(
                name="Cabinet M3 Integration",
                pass_tier="CABINET",
                expires_at=datetime.now(UTC) + timedelta(days=30),
            )
            db.add(ws)
            await db.flush()
            user = User(workspace_id=ws.id, email=f"m3-{uuid.uuid4().hex[:8]}@example.fr")
            db.add(user)
            await db.flush()
            folder = ClientFolder(
                workspace_id=ws.id, company_name="Client M3 SAS", siren="732829320"
            )
            db.add(folder)
            await db.commit()
            jwt_token = create_access_token(user.id, ws.id)
            folder_id = str(folder.id)

        async with httpx.AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://testserver",
            cookies={ACCESS_COOKIE_NAME: jwt_token},
        ) as cab_api:
            logo_resp = await cab_api.post(
                "/api/v1/workspace/branding",
                files={"file": ("logo.png", _make_png_logo(), "image/png")},
            )
            assert logo_resp.status_code == 200

            cab_upload = await cab_api.post(
                "/api/v1/jobs/pdf-audit",
                data={"client_folder_id": folder_id},
                files={"file": ("facture.pdf", pdf_bytes, "application/pdf")},
            )
            assert cab_upload.status_code == 202
            cab_job_id = cab_upload.json()["job_id"]

            await run_audit_pdf_job(
                cab_job_id,
                session_factory=db_session_factory,
                extractor=MockInvoiceExtractor(),
            )

            cab_report = await cab_api.get(f"/api/v1/jobs/{cab_job_id}/audit/report")
            assert cab_report.status_code == 200
            assert cab_report.content.startswith(b"%PDF-")
            with fitz.open(stream=cab_report.content, filetype="pdf") as doc:
                text = "\n".join(doc.load_page(i).get_text("text") for i in range(doc.page_count))
            assert "Cabinet M3 Integration" in text
    finally:
        app.dependency_overrides.clear()
