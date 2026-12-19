"""FastAPI M4 Factur-X 1.10 generation and validation endpoints (SWE-FTX-001, SWE-FTX-002)."""

from __future__ import annotations

import asyncio
import logging
import re
import time
import uuid
from typing import Annotated, Any

from fastapi import APIRouter, Body, Depends, File, HTTPException, Request, Response, UploadFile
from fastapi.responses import JSONResponse
from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.core.logging import log_event
from app.core.rate_limit import limit_uploads_per_ip
from app.core.security import (
    AuthContext,
    create_signed_anon_token,
    get_optional_auth,
    get_valid_anon_token_from_request,
    set_anon_cookie,
)
from app.db.models import Job
from app.db.session import get_db
from app.modules.facturx.generator import generate_facturx_pdf
from app.modules.facturx.schemas import FacturXInvoiceRequest, format_pydantic_errors_fr
from app.modules.facturx.validator import FacturXInputError, validate_facturx_bytes

router = APIRouter(
    prefix="/api/v1/facturx",
    tags=["facturx"],
    dependencies=[Depends(limit_uploads_per_ip("facturx"))],
)

_SAFE_FILENAME_RE = re.compile(r"[^A-Za-z0-9._-]+")


def _resolve_tenant(
    request: Request,
    auth: AuthContext | None,
) -> tuple[uuid.UUID | None, str | None, bool, bool]:
    if auth is not None:
        return auth.workspace.id, None, False, auth.is_cabinet_active
    anon_token = get_valid_anon_token_from_request(request)
    is_new_token = anon_token is None
    if anon_token is None:
        anon_token = create_signed_anon_token()
    return None, anon_token, is_new_token, False


@router.post("/generate")
async def generate_facturx_endpoint(
    request: Request,
    payload: Annotated[dict[str, Any], Body(...)],
    db: Annotated[AsyncSession, Depends(get_db)],
    auth: Annotated[AuthContext | None, Depends(get_optional_auth)],
) -> Response:
    """Generate a Factur-X 1.10 (EN 16931) PDF/A-3 specimen from structured French invoice JSON."""
    started = time.perf_counter()
    try:
        invoice_req = FacturXInvoiceRequest.model_validate(payload)
    except ValidationError as exc:
        summary_fr, field_errors = format_pydantic_errors_fr(exc)
        return JSONResponse(
            status_code=422,
            content={"detail": summary_fr, "field_errors": field_errors},
        )

    workspace_id, anon_token, is_new_token, is_unlocked = _resolve_tenant(request, auth)
    pdf_bytes = await asyncio.to_thread(generate_facturx_pdf, invoice_req)
    duration_ms = round((time.perf_counter() - started) * 1000, 2)

    job_id = uuid.uuid4()
    job = Job(
        id=job_id,
        workspace_id=workspace_id,
        anon_session_token=anon_token,
        job_type="FACTURX_GEN",
        status="COMPLETED",
        progress_pct=100,
        total_rows=len(invoice_req.lines),
        processed_rows=len(invoice_req.lines),
        summary_stats={
            "profile": "EN 16931",
            "line_count": len(invoice_req.lines),
            "duration_ms": duration_ms,
        },
        is_unlocked=is_unlocked,
    )
    db.add(job)
    await db.commit()

    log_event(
        logging.INFO,
        "facturx_generated",
        module="facturx",
        job_id=job_id,
        line_count=len(invoice_req.lines),
        duration_ms=duration_ms,
    )

    safe_num = _SAFE_FILENAME_RE.sub("-", invoice_req.invoice_number).strip("-") or "modele"
    resp = Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="facturx-specimen-{safe_num}.pdf"',
        },
    )
    if is_new_token and anon_token is not None:
        set_anon_cookie(resp, anon_token)
    return resp


@router.post("/validate")
async def validate_facturx_endpoint(
    request: Request,
    response: Response,
    file: Annotated[UploadFile, File(...)],
    db: Annotated[AsyncSession, Depends(get_db)],
    auth: Annotated[AuthContext | None, Depends(get_optional_auth)],
) -> dict[str, Any]:
    """Validate a Factur-X PDF/A-3 or standalone CII XML through the 3-stage pipeline."""
    started = time.perf_counter()
    workspace_id, anon_token, is_new_token, is_unlocked = _resolve_tenant(request, auth)

    limit = settings.max_pdf_bytes
    raw_bytes = await file.read(limit + 1)
    if len(raw_bytes) > limit:
        max_mb = limit // (1024 * 1024)
        raise HTTPException(
            status_code=413,
            detail=f"Le fichier dépasse la taille maximale autorisée ({max_mb} Mo).",
        )

    try:
        result = await asyncio.to_thread(validate_facturx_bytes, raw_bytes, file.filename)
    except FacturXInputError as exc:
        raise HTTPException(status_code=exc.http_status, detail=exc.message) from exc

    duration_ms = round((time.perf_counter() - started) * 1000, 2)
    job_id = uuid.uuid4()
    job = Job(
        id=job_id,
        workspace_id=workspace_id,
        anon_session_token=anon_token,
        job_type="FACTURX_VAL",
        status="COMPLETED",
        progress_pct=100,
        total_rows=1,
        processed_rows=1,
        summary_stats={
            "valid": result.valid,
            "profile_detected": result.profile_detected,
            "error_count": len(result.errors),
            "warning_count": len(result.warnings),
            "duration_ms": duration_ms,
        },
        is_unlocked=is_unlocked,
    )
    db.add(job)
    await db.commit()

    log_event(
        logging.INFO,
        "facturx_validated",
        module="facturx",
        job_id=job_id,
        valid=result.valid,
        error_count=len(result.errors),
        duration_ms=duration_ms,
    )

    if is_new_token and anon_token is not None:
        set_anon_cookie(response, anon_token)

    return result.model_dump()
