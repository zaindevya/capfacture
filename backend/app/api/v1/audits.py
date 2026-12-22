"""FastAPI M3 PDF invoice compliance audit endpoints (SWE-AUD-001, SWE-WRK-001, SWE-SEC-002)."""

from __future__ import annotations

import logging
import time
import uuid
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
from typing import Annotated, Any

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, Response, UploadFile
from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.core.logging import log_event
from app.core.rate_limit import client_ip, enforce_rate_limit
from app.core.security import (
    AuthContext,
    create_signed_anon_token,
    get_optional_auth,
    get_owned_job,
    get_valid_anon_token_from_request,
    set_anon_cookie,
)
from app.db.models import AuditReport, ClientFolder, Job, Workspace
from app.db.session import get_db
from app.modules.auditor.extractor import PdfValidationError, validate_pdf_bytes
from app.storage.s3 import S3StorageClient
from app.worker.app import procrastinate_app
from app.worker.tasks import defer_audit_pdf_job

router = APIRouter(prefix="/api/v1/jobs", tags=["audits"])

AuditEnqueueFn = Callable[[str], Awaitable[None]]


def get_s3_client() -> S3StorageClient:
    """Dependency returning the ephemeral S3 storage client."""
    return S3StorageClient()


async def _default_audit_enqueue(job_id: str) -> None:
    async with procrastinate_app.open_async():
        await defer_audit_pdf_job(job_id)


def get_audit_enqueue_fn() -> AuditEnqueueFn:
    """Dependency returning the async PDF audit enqueue callable."""
    return _default_audit_enqueue


async def _read_bounded_pdf(file: UploadFile) -> bytes:
    limit = settings.max_pdf_bytes
    data = await file.read(limit + 1)
    if len(data) > limit:
        max_mb = limit // (1024 * 1024)
        raise HTTPException(
            status_code=413,
            detail=f"Le fichier PDF dépasse la taille maximale autorisée ({max_mb} Mo).",
        )
    return data


async def _lock_tenant_for_free_quota(
    db: AsyncSession,
    *,
    workspace_id: uuid.UUID | None,
    anon_token: str | None,
) -> None:
    """Serialize concurrent free-audit requests of one tenant until the transaction ends."""
    if workspace_id is not None:
        await db.execute(select(Workspace.id).where(Workspace.id == workspace_id).with_for_update())
    elif anon_token is not None:
        await db.execute(select(func.pg_advisory_xact_lock(func.hashtext(anon_token))))


async def _count_live_pdf_audits(
    db: AsyncSession,
    *,
    workspace_id: uuid.UUID | None,
    anon_token: str | None,
) -> int:
    """Count live (non-failed, unexpired) PDF audit jobs held by the tenant."""
    if workspace_id is not None:
        tenant_filter = Job.workspace_id == workspace_id
    else:
        tenant_filter = and_(Job.workspace_id.is_(None), Job.anon_session_token == anon_token)
    stmt = select(func.count(Job.id)).where(
        tenant_filter,
        Job.job_type == "PDF_AUDIT",
        Job.status.in_(("PENDING", "RUNNING", "COMPLETED")),
        Job.expires_at > datetime.now(UTC),
    )
    return int((await db.execute(stmt)).scalar_one() or 0)


@router.post("/pdf-audit", status_code=202)
async def upload_pdf_audit_job(
    request: Request,
    response: Response,
    file: Annotated[UploadFile, File(...)],
    db: Annotated[AsyncSession, Depends(get_db)],
    s3: Annotated[S3StorageClient, Depends(get_s3_client)],
    enqueue: Annotated[AuditEnqueueFn, Depends(get_audit_enqueue_fn)],
    auth: Annotated[AuthContext | None, Depends(get_optional_auth)],
    client_folder_id: Annotated[uuid.UUID | None, Form()] = None,
) -> dict[str, str]:
    """Validate and store a sample invoice PDF, then enqueue the M3 compliance audit."""
    started = time.perf_counter()

    if client_folder_id is not None:
        if auth is None:
            raise HTTPException(status_code=404, detail="Dossier client introuvable.")
        folder = (
            await db.execute(
                select(ClientFolder).where(
                    ClientFolder.id == client_folder_id,
                    ClientFolder.workspace_id == auth.workspace.id,
                )
            )
        ).scalar_one_or_none()
        if folder is None:
            raise HTTPException(status_code=404, detail="Dossier client introuvable.")

    if auth is not None:
        workspace_id = auth.workspace.id
        anon_token = None
        is_new_token = False
        is_unlocked = auth.has_paid_pass
        if auth.is_cabinet_active:
            audit_limit: int | None = None
        elif auth.is_pme_active:
            audit_limit = settings.pme_pdf_audit_limit
        else:
            audit_limit = 1
        check_quota = audit_limit is not None
    else:
        workspace_id = None
        anon_token = get_valid_anon_token_from_request(request)
        is_new_token = anon_token is None
        if anon_token is None:
            anon_token = create_signed_anon_token()
        is_unlocked = False
        audit_limit = 1
        check_quota = not is_new_token

    if not is_unlocked:
        # Cookie-less / multi-account bypasses of the free quota are bounded per IP.
        enforce_rate_limit(
            "pdf_audit_ip",
            client_ip(request),
            limit=settings.rate_limit_pdf_audit_per_ip,
            window_seconds=settings.rate_limit_pdf_audit_window_seconds,
        )

    raw_bytes = await _read_bounded_pdf(file)
    try:
        page_count = validate_pdf_bytes(raw_bytes, file.filename)
    except PdfValidationError as exc:
        raise HTTPException(status_code=exc.http_status, detail=exc.message) from exc

    if check_quota and audit_limit is not None:
        await _lock_tenant_for_free_quota(db, workspace_id=workspace_id, anon_token=anon_token)
        used = await _count_live_pdf_audits(db, workspace_id=workspace_id, anon_token=anon_token)
        if used >= audit_limit:
            if auth is not None and auth.is_pme_active:
                raise HTTPException(
                    status_code=402,
                    detail=(
                        "Vous avez atteint la limite de 10 audits PDF inclus dans votre Pass PME. "
                        "Passez au Pack Cabinet (299 € HT) pour des audits illimités "
                        "en marque blanche."
                    ),
                )
            raise HTTPException(
                status_code=402,
                detail=(
                    "Votre audit PDF gratuit a déjà été utilisé. "
                    "Activez le Pass PME (10 audits inclus, 49 € HT) ou le Pack Cabinet "
                    "(audits illimités, 299 € HT)."
                ),
            )

    job_id = uuid.uuid4()
    s3_key = f"jobs/{job_id}/input.pdf"
    await s3.put_object(
        key=s3_key,
        data=raw_bytes,
        content_type="application/pdf",
    )

    job = Job(
        id=job_id,
        workspace_id=workspace_id,
        client_folder_id=client_folder_id,
        anon_session_token=anon_token,
        job_type="PDF_AUDIT",
        status="PENDING",
        progress_pct=0,
        total_rows=page_count,
        processed_rows=0,
        summary_stats={"page_count": page_count},
        is_unlocked=is_unlocked,
        input_s3_key=s3_key,
    )
    db.add(job)
    await db.commit()

    try:
        await enqueue(str(job_id))
    except Exception as exc:
        job.status = "FAILED"
        await db.commit()
        raise HTTPException(
            status_code=503,
            detail="Service momentanément indisponible. Veuillez réessayer dans quelques instants.",
        ) from exc
    if is_new_token and anon_token is not None:
        set_anon_cookie(response, anon_token)

    log_event(
        logging.INFO,
        "pdf_audit_job_created",
        module="api",
        job_id=job_id,
        page_count=page_count,
        duration_ms=round((time.perf_counter() - started) * 1000, 2),
    )
    return {"job_id": str(job_id)}


@router.get("/{job_id}/audit")
async def get_pdf_audit_result(
    job_id: uuid.UUID,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    auth: Annotated[AuthContext | None, Depends(get_optional_auth)],
) -> dict[str, Any]:
    """Return tenant-scoped PDF audit status, extracted JSON, and deterministic rule results."""
    anon_token = get_valid_anon_token_from_request(request)
    workspace_id = auth.workspace.id if auth is not None else None
    job = await get_owned_job(job_id, db, anon_token, workspace_id=workspace_id)
    if job.job_type != "PDF_AUDIT":
        raise HTTPException(status_code=404, detail="Audit PDF introuvable.")

    report = (
        await db.execute(select(AuditReport).where(AuditReport.job_id == job.id))
    ).scalar_one_or_none()

    overall_score = job.summary_stats.get("overall_score") if job.summary_stats else None
    return {
        "job_id": str(job.id),
        "client_folder_id": str(job.client_folder_id) if job.client_folder_id else None,
        "status": job.status,
        "progress_pct": job.progress_pct,
        "overall_score": overall_score,
        "summary_stats": job.summary_stats,
        "extracted_json": report.extracted_json if report is not None else None,
        "rule_results": report.rule_results if report is not None else None,
        "report_ready": report is not None and bool(report.report_s3_key),
    }


@router.get("/{job_id}/audit/report")
async def download_pdf_audit_report(
    job_id: uuid.UUID,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    s3: Annotated[S3StorageClient, Depends(get_s3_client)],
    auth: Annotated[AuthContext | None, Depends(get_optional_auth)],
) -> Response:
    """Stream the generated WeasyPrint PDF compliance audit report."""
    anon_token = get_valid_anon_token_from_request(request)
    workspace_id = auth.workspace.id if auth is not None else None
    job = await get_owned_job(job_id, db, anon_token, workspace_id=workspace_id)
    if job.job_type != "PDF_AUDIT":
        raise HTTPException(status_code=404, detail="Audit PDF introuvable.")

    report = (
        await db.execute(select(AuditReport).where(AuditReport.job_id == job.id))
    ).scalar_one_or_none()
    if report is None or not report.report_s3_key:
        raise HTTPException(
            status_code=404,
            detail="Le rapport PDF n'est pas encore disponible.",
        )

    pdf_bytes = await s3.get_object(report.report_s3_key)
    short_id = str(job.id)[:8]
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="audit-facture-{short_id}.pdf"',
        },
    )
