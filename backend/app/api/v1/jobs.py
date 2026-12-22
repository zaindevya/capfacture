"""FastAPI M1/M2 CSV cleaner & Annuaire endpoints."""

from __future__ import annotations

import asyncio
import json
import logging
import time
import uuid
from collections.abc import AsyncGenerator, Awaitable, Callable
from pathlib import Path
from typing import Annotated, Any

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    Query,
    Request,
    Response,
    UploadFile,
)
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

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
from app.db.models import CleanRow, ClientFolder, Job
from app.db.session import async_session_factory, get_db
from app.modules.cleaner.annuaire import EmptyAnnuaireExportError
from app.modules.cleaner.exporter import (
    build_annuaire_export,
    export_rows_to_csv,
    export_rows_to_xlsx,
    parse_chorus_pro_import,
)
from app.modules.cleaner.pipeline import prepare_local_rows
from app.modules.cleaner.presets import PRESET_NAMES, export_preset_csv, export_preset_xlsx
from app.modules.cleaner.sniffer import IngestionError, ingest_file
from app.storage.s3 import S3StorageClient
from app.worker.app import procrastinate_app
from app.worker.tasks import defer_enrich_csv_job, purge_job_data


async def _read_bounded(file: UploadFile) -> bytes:
    """Read an upload fully, rejecting it with HTTP 413 beyond the configured size cap."""
    limit = settings.max_upload_bytes
    data = await file.read(limit + 1)
    if len(data) > limit:
        raise HTTPException(
            status_code=413,
            detail=f"Fichier trop volumineux (maximum {limit // (1024 * 1024)} Mo).",
        )
    return data


router = APIRouter(prefix="/api/v1/jobs", tags=["jobs"])

EnqueueFn = Callable[[str], Awaitable[None]]


def get_s3_client() -> S3StorageClient:
    """Dependency returning the ephemeral S3 storage client."""
    return S3StorageClient()


async def _default_enqueue(job_id: str) -> None:
    async with procrastinate_app.open_async():
        await defer_enrich_csv_job(job_id)


def get_enqueue_fn() -> EnqueueFn:
    """Dependency returning the async job enqueue callable."""
    return _default_enqueue


def get_session_factory() -> async_sessionmaker[AsyncSession]:
    """Dependency returning the async session factory without acquiring a connection."""
    return async_session_factory


@router.post("/csv", status_code=202)
async def upload_csv_job(
    request: Request,
    response: Response,
    file: Annotated[UploadFile, File(...)],
    db: Annotated[AsyncSession, Depends(get_db)],
    s3: Annotated[S3StorageClient, Depends(get_s3_client)],
    enqueue: Annotated[EnqueueFn, Depends(get_enqueue_fn)],
    auth: Annotated[AuthContext | None, Depends(get_optional_auth)],
    client_folder_id: Annotated[uuid.UUID | None, Form()] = None,
) -> dict[str, str]:
    """Ingest CSV/Excel, run 100% local checks, store in S3, and enqueue DINUM enrichment."""
    started = time.perf_counter()

    if auth is not None and auth.has_paid_pass:
        enforce_rate_limit(
            "csv_upload_paid",
            client_ip(request),
            limit=settings.rate_limit_upload_per_ip,
            window_seconds=settings.rate_limit_window_seconds,
        )
    else:
        enforce_rate_limit(
            "csv_upload_free",
            client_ip(request),
            limit=settings.rate_limit_free_csv_per_ip,
            window_seconds=settings.rate_limit_free_csv_window_seconds,
        )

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

    raw_bytes = await _read_bounded(file)
    filename = file.filename or "upload.csv"

    try:
        # CPU-bound polars/calamine parsing must not block the event loop.
        ingestion = await asyncio.to_thread(ingest_file, raw_bytes, filename)
    except IngestionError as exc:
        raise HTTPException(status_code=exc.http_status, detail=exc.message) from exc

    prepared_rows, summary_stats = await asyncio.to_thread(prepare_local_rows, ingestion)
    job_id = uuid.uuid4()
    ext = Path(filename).suffix.lower() or ".csv"
    s3_key = f"jobs/{job_id}/input{ext}"

    await s3.put_object(
        key=s3_key,
        data=raw_bytes,
        content_type=file.content_type or "application/octet-stream",
    )

    is_small_free = len(prepared_rows) <= settings.free_preview_limit

    if auth is not None:
        workspace_id = auth.workspace.id
        anon_token = None
        is_new_token = False
        is_unlocked = auth.has_paid_pass or is_small_free
    else:
        workspace_id = None
        anon_token = get_valid_anon_token_from_request(request)
        is_new_token = anon_token is None
        if anon_token is None:
            anon_token = create_signed_anon_token()
        is_unlocked = is_small_free

    job = Job(
        id=job_id,
        workspace_id=workspace_id,
        client_folder_id=client_folder_id,
        anon_session_token=anon_token,
        job_type="CSV_CLEAN",
        status="PENDING",
        progress_pct=0,
        total_rows=len(prepared_rows),
        processed_rows=0,
        summary_stats=summary_stats,
        is_unlocked=is_unlocked,
        input_s3_key=s3_key,
    )
    db.add(job)
    db.add_all(
        [
            CleanRow(
                job_id=job_id,
                row_index=row["row_index"],
                matched_siren=row["matched_siren"],
                raw_data=row["raw_data"],
                enriched_data=row["enriched_data"],
                status=row["status"],
            )
            for row in prepared_rows
        ]
    )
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
    if is_new_token:
        set_anon_cookie(response, anon_token)

    log_event(
        logging.INFO,
        "csv_job_created",
        module="api",
        job_id=job_id,
        total_rows=len(prepared_rows),
        duration_ms=round((time.perf_counter() - started) * 1000, 2),
    )
    return {"job_id": str(job_id)}


@router.get("/{job_id}/events")
async def stream_job_events(
    job_id: uuid.UUID,
    request: Request,
    session_factory: Annotated[async_sessionmaker[AsyncSession], Depends(get_session_factory)],
) -> StreamingResponse:
    """Emit SSE progress events every <= 2s until PARTIAL_FREE, COMPLETED, or FAILED.

    No ``Depends(get_db)`` here on purpose: a pooled connection must never be held for the whole
    lifetime of a stream. Ownership is checked up front in a short session, then every poll tick
    opens and closes its own session before sleeping.
    """
    anon_token = get_valid_anon_token_from_request(request)
    async with session_factory() as session:
        auth = await get_optional_auth(request, session)
        workspace_id = auth.workspace.id if auth is not None else None
        # Validate ownership & 24h TTL upfront before opening the stream
        await get_owned_job(job_id, session, anon_token, workspace_id=workspace_id)

    async def event_generator() -> AsyncGenerator[str, None]:
        started = time.monotonic()
        while True:
            try:
                async with session_factory() as session:
                    current_job = await get_owned_job(
                        job_id, session, anon_token, workspace_id=workspace_id
                    )
                    progress = current_job.progress_pct
                    processed = current_job.processed_rows
                    total = current_job.total_rows
                    status = current_job.status
            except HTTPException as exc:
                # Job expired or purged mid-stream: tell the client, then close cleanly.
                yield f"data: {json.dumps({'status': 'FAILED', 'error': exc.detail})}\n\n"
                break

            eta_seconds: int | None = None
            if processed > 0 and total > processed:
                elapsed = max(0.1, time.monotonic() - started)
                rate = processed / elapsed
                eta_seconds = int((total - processed) / rate)

            payload = {
                "progress": progress,
                "processed_rows": processed,
                "total_rows": total,
                "status": status,
                "eta_seconds": eta_seconds,
            }
            yield f"data: {json.dumps(payload)}\n\n"

            if status in {"PARTIAL_FREE", "COMPLETED", "FAILED"}:
                break
            # Session is already closed here: no DB connection is held while sleeping.
            await asyncio.sleep(min(2.0, settings.sse_poll_interval_seconds))

    return StreamingResponse(event_generator(), media_type="text/event-stream")


@router.get("/{job_id}/preview")
async def preview_job(
    job_id: uuid.UUID,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    auth: Annotated[AuthContext | None, Depends(get_optional_auth)],
) -> dict[str, Any]:
    """Return summary_stats and rows (strictly capped to first 100 rows when locked)."""
    anon_token = get_valid_anon_token_from_request(request)
    workspace_id = auth.workspace.id if auth is not None else None
    job = await get_owned_job(job_id, db, anon_token, workspace_id=workspace_id)

    stmt = select(CleanRow).where(CleanRow.job_id == job_id).order_by(CleanRow.row_index)
    if not job.is_unlocked:
        stmt = stmt.where(CleanRow.row_index < settings.free_preview_limit)

    rows = (await db.execute(stmt)).scalars().all()
    return {
        "job_id": str(job.id),
        "client_folder_id": str(job.client_folder_id) if job.client_folder_id else None,
        "status": job.status,
        "total": job.total_rows,
        "total_rows": job.total_rows,
        "processed_rows": job.processed_rows,
        "is_unlocked": job.is_unlocked,
        "summary_stats": job.summary_stats,
        "rows": [
            {
                "row_index": r.row_index,
                "matched_siren": r.matched_siren.strip() if r.matched_siren else None,
                "status": r.status,
                "raw_data": r.raw_data,
                "enriched_data": r.enriched_data,
            }
            for r in rows
        ],
    }


@router.get("/{job_id}/export")
async def export_job(
    job_id: uuid.UUID,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    auth: Annotated[AuthContext | None, Depends(get_optional_auth)],
    format: Annotated[str, Query()] = "csv",
    preset: Annotated[str, Query()] = "standard",
) -> Response:
    """Export full cleaned CSV/XLSX or Chorus Pro Annuaire .txt ZIP (requires unlock).

    `preset` (standard|pennylane|tiime|sage_cegid) only reshapes columns of the csv/xlsx
    file locally for a manual import; nothing is transmitted to any PA.
    """
    if preset not in PRESET_NAMES:
        raise HTTPException(
            status_code=400,
            detail="Préréglage d'export non pris en charge. "
            "Utilisez standard, pennylane, tiime ou sage_cegid.",
        )
    anon_token = get_valid_anon_token_from_request(request)
    workspace_id = auth.workspace.id if auth is not None else None
    job = await get_owned_job(job_id, db, anon_token, workspace_id=workspace_id)

    if not job.is_unlocked:
        raise HTTPException(
            status_code=402,
            detail="Le déverrouillage du traitement est requis pour exporter le fichier complet.",
        )

    stmt = select(CleanRow).where(CleanRow.job_id == job_id).order_by(CleanRow.row_index)
    rows = list((await db.execute(stmt)).scalars().all())

    suffix = "" if preset == "standard" else f"_{preset}"
    if format == "csv":
        content = (
            export_rows_to_csv(rows) if preset == "standard" else export_preset_csv(rows, preset)
        )
        return Response(
            content=content,
            media_type="text/csv; charset=utf-8",
            headers={
                "Content-Disposition": f'attachment; filename="tierscheck{suffix}_{job_id}.csv"'
            },
        )
    if format == "xlsx":
        content = (
            export_rows_to_xlsx(rows) if preset == "standard" else export_preset_xlsx(rows, preset)
        )
        return Response(
            content=content,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={
                "Content-Disposition": f'attachment; filename="tierscheck{suffix}_{job_id}.xlsx"'
            },
        )
    if format == "annuaire_txt":
        try:
            export_res = build_annuaire_export(rows)
        except EmptyAnnuaireExportError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        log_event(
            logging.INFO,
            "annuaire_export_completed",
            module="api",
            job_id=job_id,
            included_sirens=export_res.included_siren_count,
            excluded_rows=export_res.excluded_row_count,
        )
        return Response(
            content=export_res.zip_bytes,
            media_type="application/zip",
            headers={
                "Content-Disposition": f'attachment; filename="annuaire_{job_id}.zip"',
                "X-Annuaire-Included-Sirens": str(export_res.included_siren_count),
                "X-Annuaire-Excluded-Rows": str(export_res.excluded_row_count),
            },
        )

    raise HTTPException(
        status_code=400,
        detail="Format d'export non pris en charge. Utilisez csv, xlsx ou annuaire_txt.",
    )


@router.post("/{job_id}/annuaire-import")
async def import_annuaire_results(
    job_id: uuid.UUID,
    request: Request,
    file: Annotated[UploadFile, File(...)],
    db: Annotated[AsyncSession, Depends(get_db)],
    auth: Annotated[AuthContext | None, Depends(get_optional_auth)],
) -> dict[str, int]:
    """Import Chorus Pro Annuaire result CSV/TXT and left-join PA status onto clean_rows."""
    anon_token = get_valid_anon_token_from_request(request)
    workspace_id = auth.workspace.id if auth is not None else None
    job = await get_owned_job(job_id, db, anon_token, workspace_id=workspace_id)

    if not job.is_unlocked:
        raise HTTPException(
            status_code=402,
            detail=(
                "Le déverrouillage du traitement est requis pour importer les résultats Annuaire."
            ),
        )

    raw_bytes = await _read_bounded(file)
    try:
        pa_map = parse_chorus_pro_import(raw_bytes)
    except IngestionError as exc:
        raise HTTPException(status_code=exc.http_status, detail=exc.message) from exc

    stmt = select(CleanRow).where(CleanRow.job_id == job_id).order_by(CleanRow.row_index)
    rows = list((await db.execute(stmt)).scalars().all())

    matched = 0
    unmatched = 0
    for row in rows:
        siren = row.matched_siren.strip() if row.matched_siren else None
        new_enriched = dict(row.enriched_data or {})
        if siren and siren in pa_map:
            pa_status, pa_routing_id = pa_map[siren]
            new_enriched["pa_status"] = pa_status
            new_enriched["pa_routing_id"] = pa_routing_id
            matched += 1
        else:
            new_enriched["pa_status"] = "UNKNOWN_ANNUAIRE"
            new_enriched["pa_routing_id"] = None
            unmatched += 1
        row.enriched_data = new_enriched

    await db.commit()
    log_event(
        logging.INFO,
        "annuaire_import_completed",
        module="api",
        job_id=job_id,
        matched=matched,
        unmatched=unmatched,
    )
    return {"matched": matched, "unmatched": unmatched, "total": len(rows)}


@router.delete("/{job_id}")
async def delete_job(
    job_id: uuid.UUID,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    s3: Annotated[S3StorageClient, Depends(get_s3_client)],
    auth: Annotated[AuthContext | None, Depends(get_optional_auth)],
) -> dict[str, bool]:
    """Immediately purge a job, its child rows, and its S3 objects (SWE-SEC-001, SWE-SEC-002)."""
    anon_token = get_valid_anon_token_from_request(request)
    workspace_id = auth.workspace.id if auth is not None else None
    job = await get_owned_job(job_id, db, anon_token, workspace_id=workspace_id)
    job_type = job.job_type

    purged = await purge_job_data(db, job, s3)
    if not purged:
        await db.rollback()
        raise HTTPException(
            status_code=503,
            detail=(
                "Impossible de supprimer les fichiers pour le moment. "
                "Veuillez réessayer dans quelques instants."
            ),
        )

    await db.commit()
    log_event(
        logging.INFO,
        "job_purged",
        module="api",
        job_id=job_id,
        job_type=job_type,
        action="USER_IMMEDIATE_PURGE",
    )
    return {"deleted": True}
