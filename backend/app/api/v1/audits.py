"""FastAPI M3 PDF invoice compliance audit endpoints (SWE-AUD-001, SWE-WRK-001, SWE-SEC-002)."""

from __future__ import annotations

import logging
import time
import uuid
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
from typing import Annotated, Any

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, Response, UploadFile
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.core.logging import log_event
from app.core.security import (
    AuthContext,
    create_signed_anon_token,
    get_optional_auth,
    get_owned_job,
    get_valid_anon_token_from_request,
    set_anon_cookie,
)
from app.db.models import AuditReport, ClientFolder, Job
from app.db.session import get_db
from app.modules.auditor.extractor import PdfValidationError, validate_pdf_bytes
from app.storage.s3 import S3StorageClient
from app.worker.app import procrastinate_app
from app.worker.tasks import audit_pdf_job

router = APIRouter(prefix="/api/v1/jobs", tags=["audits"])

AuditEnqueueFn = Callable[[str], Awaitable[None]]


def get_s3_client() -> S3StorageClient:
    """Dependency returning the ephemeral S3 storage client."""
    return S3StorageClient()


async def _default_audit_enqueue(job_id: str) -> None:
    async with procrastinate_app.open_async():
        await audit_pdf_job.defer_async(job_id=job_id)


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
        is_unlocked = auth.is_cabinet_active
    else:
        workspace_id = None
        anon_token = get_valid_anon_token_from_request(request)
        is_new_token = anon_token is None
        if anon_token is None:
            anon_token = create_signed_anon_token()
        else:
            existing_stmt = (
                select(Job.id)
                .where(
                    Job.workspace_id.is_(None),
                    Job.anon_session_token == anon_token,
                    Job.job_type == "PDF_AUDIT",
                    Job.status.in_(("PENDING", "RUNNING", "COMPLETED")),
                    Job.expires_at > datetime.now(UTC),
                )
                .limit(1)
            )
            if (await db.execute(existing_stmt)).scalar_one_or_none() is not None:
                raise HTTPException(
                    status_code=402,
                    detail=(
                        "Votre audit PDF gratuit a déjà été utilisé pour cette session. "
                        "Connectez-vous à un Espace Cabinet actif pour auditer d'autres factures."
                    ),
                )
        is_unlocked = False

    raw_bytes = await _read_bounded_pdf(file)
    try:
        page_count = validate_pdf_bytes(raw_bytes, file.filename)
    except PdfValidationError as exc:
        raise HTTPException(status_code=exc.http_status, detail=exc.message) from exc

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

    await enqueue(str(job_id))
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
