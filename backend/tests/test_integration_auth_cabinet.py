"""Integration tests for magic-link auth, cabinet workspaces, and tenant isolation."""

from __future__ import annotations

import uuid
from collections.abc import AsyncGenerator
from datetime import UTC, datetime, timedelta
from urllib.parse import parse_qs, urlparse

import httpx
import pytest
from httpx import ASGITransport
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.api.v1.jobs import get_enqueue_fn
from app.config import settings
from app.core.mailer import EmailMessage, get_mailer
from app.core.security import ACCESS_COOKIE_NAME, ANON_COOKIE_NAME, hash_magic_token
from app.db.models import MagicLink, User, Workspace
from app.db.session import get_db
from app.main import app
from app.storage.s3 import S3StorageClient

pytestmark = pytest.mark.integration


class CapturingMailer:
    """In-memory mailer capturing outgoing magic-link emails during integration tests."""

    def __init__(self) -> None:
        self.messages: list[EmailMessage] = []

    async def send(self, message: EmailMessage) -> None:
        self.messages.append(message)


def _extract_token_from_email(html_body: str) -> str:
    start = html_body.index('href="') + len('href="')
    end = html_body.index('"', start)
    url = html_body[start:end]
    return parse_qs(urlparse(url).query)["token"][0]


@pytest.fixture
async def db_session_factory() -> AsyncGenerator[async_sessionmaker[AsyncSession], None]:
    await S3StorageClient().ensure_bucket_exists(apply_24h_lifecycle=True)
    engine = create_async_engine(settings.database_url, poolclass=NullPool)
    factory = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)
    yield factory
    await engine.dispose()


@pytest.mark.swe("SWE-WRK-002")
@pytest.mark.swe("SWE-SEC-002")
async def test_magic_link_cabinet_flow_and_tenant_isolation(
    db_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    """End-to-end auth, single-use & expiry, 403/201 folders, branding, and 404 isolation."""
    mailer = CapturingMailer()
    enqueued: list[str] = []

    async def fake_enqueue(job_id: str) -> None:
        enqueued.append(job_id)

    async def override_get_db() -> AsyncGenerator[AsyncSession, None]:
        async with db_session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_mailer] = lambda: mailer
    app.dependency_overrides[get_enqueue_fn] = lambda: fake_enqueue

    email_a = f"cabinet-a-{uuid.uuid4().hex[:8]}@exemple.fr"
    email_b = f"cabinet-b-{uuid.uuid4().hex[:8]}@exemple.fr"

    try:
        async with (
            httpx.AsyncClient(
                transport=ASGITransport(app=app),
                base_url="http://testserver",
            ) as client_a,
            httpx.AsyncClient(
                transport=ASGITransport(app=app),
                base_url="http://testserver",
            ) as client_b,
            httpx.AsyncClient(
                transport=ASGITransport(app=app),
                base_url="http://testserver",
            ) as anon_client,
        ):
            # 1. Request magic link for Cabinet A -> 202 + French email
            resp = await client_a.post("/api/v1/auth/magic-link", json={"email": email_a})
            assert resp.status_code == 202
            assert len(mailer.messages) == 1
            raw_token = _extract_token_from_email(mailer.messages[0].html_body)

            # 2. Verify magic link -> 200 + HttpOnly access_token cookie
            verify_resp = await client_a.post("/api/v1/auth/verify", json={"token": raw_token})
            assert verify_resp.status_code == 200
            assert ACCESS_COOKIE_NAME in client_a.cookies
            assert verify_resp.json()["workspace"]["is_cabinet_active"] is False

            # 3. Single-use rejection: second verify returns 400 in French
            replay_resp = await client_a.post("/api/v1/auth/verify", json={"token": raw_token})
            assert replay_resp.status_code == 400
            assert "invalide ou a expiré" in replay_resp.json()["detail"]

            # 4. Expired 15-min token rejection
            await client_a.post("/api/v1/auth/magic-link", json={"email": email_a})
            expired_token = _extract_token_from_email(mailer.messages[-1].html_body)
            async with db_session_factory() as db:
                await db.execute(
                    update(MagicLink)
                    .where(MagicLink.token_hash == hash_magic_token(expired_token))
                    .values(expires_at=datetime.now(UTC) - timedelta(minutes=1))
                )
                await db.commit()
            exp_resp = await client_a.post("/api/v1/auth/verify", json={"token": expired_token})
            assert exp_resp.status_code == 400

            # 5. /auth/me returns user & workspace; /folders returns 403 without active pass
            me_resp = await client_a.get("/api/v1/auth/me")
            assert me_resp.status_code == 200
            assert me_resp.json()["user"]["email"] == email_a

            no_pass_resp = await client_a.post(
                "/api/v1/folders", json={"company_name": "Client Sans Pass"}
            )
            assert no_pass_resp.status_code == 403

            # 6. Activate Cabinet Pack for Workspace A
            async with db_session_factory() as db:
                user_a = (await db.execute(select(User).where(User.email == email_a))).scalar_one()
                await db.execute(
                    update(Workspace)
                    .where(Workspace.id == user_a.workspace_id)
                    .values(
                        pass_tier="CABINET",
                        expires_at=datetime.now(UTC) + timedelta(days=365),
                    )
                )
                await db.commit()

            # 7. Create folder (201) + list folders (200)
            folder_resp = await client_a.post(
                "/api/v1/folders",
                json={"company_name": "SARL Boulangerie Dupont", "siren": "732829320"},
            )
            assert folder_resp.status_code == 201
            folder_id = folder_resp.json()["id"]

            list_resp = await client_a.get("/api/v1/folders")
            assert list_resp.status_code == 200
            assert any(f["id"] == folder_id for f in list_resp.json()["folders"])

            # 8. Upload cabinet PNG logo -> 200 + stored in tierscheck-branding
            png_bytes = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32
            logo_resp = await client_a.post(
                "/api/v1/workspace/branding",
                files={"file": ("logo.png", png_bytes, "image/png")},
            )
            assert logo_resp.status_code == 200
            assert logo_resp.json()["has_logo"] is True

            # 9. Upload CSV scoped to client_folder_id -> unlocked job in workspace A
            csv_bytes = b"siren;raison_sociale\n732829320;BOULANGERIE DUPONT\n"
            job_resp = await client_a.post(
                "/api/v1/jobs/csv",
                data={"client_folder_id": folder_id},
                files={"file": ("clients.csv", csv_bytes, "text/csv")},
            )
            assert job_resp.status_code == 202
            job_id = job_resp.json()["job_id"]

            preview_a = await client_a.get(f"/api/v1/jobs/{job_id}/preview")
            assert preview_a.status_code == 200
            assert preview_a.json()["is_unlocked"] is True
            assert preview_a.json()["client_folder_id"] == folder_id

            # 10. Authenticate Cabinet B and verify strict 404 cross-workspace isolation
            await client_b.post("/api/v1/auth/magic-link", json={"email": email_b})
            token_b = _extract_token_from_email(mailer.messages[-1].html_body)
            await client_b.post("/api/v1/auth/verify", json={"token": token_b})

            cross_preview = await client_b.get(f"/api/v1/jobs/{job_id}/preview")
            assert cross_preview.status_code == 404

            cross_upload = await client_b.post(
                "/api/v1/jobs/csv",
                data={"client_folder_id": folder_id},
                files={"file": ("clients.csv", csv_bytes, "text/csv")},
            )
            assert cross_upload.status_code == 404

            # 11. Anonymous TPE/PME flow regression check
            anon_upload = await anon_client.post(
                "/api/v1/jobs/csv",
                files={"file": ("anon.csv", csv_bytes, "text/csv")},
            )
            assert anon_upload.status_code == 202
            assert ANON_COOKIE_NAME in anon_client.cookies
            anon_job_id = anon_upload.json()["job_id"]

            anon_preview = await anon_client.get(f"/api/v1/jobs/{anon_job_id}/preview")
            assert anon_preview.status_code == 200
            assert anon_preview.json()["is_unlocked"] is False

            # Cabinet A cannot access anonymous job (404)
            assert (await client_a.get(f"/api/v1/jobs/{anon_job_id}/preview")).status_code == 404

            # 12. Logout clears access_token cookie
            logout_resp = await client_a.post("/api/v1/auth/logout")
            assert logout_resp.status_code == 200
            assert (await client_a.get("/api/v1/auth/me")).status_code == 401
    finally:
        app.dependency_overrides.clear()
