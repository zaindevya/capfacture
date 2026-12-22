"""Procrastinate tasks: DINUM enrichment worker and hourly 24h GDPR purge."""

from __future__ import annotations

import asyncio
import logging
import time
import uuid
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.config import settings
from app.core.logging import log_event
from app.db.models import AuditReport, CleanRow, Job, MagicLink, Workspace
from app.db.session import async_session_factory
from app.modules.auditor.extractor import (
    InvoiceLLMExtractor,
    extract_pdf_pages,
    get_invoice_extractor,
)
from app.modules.auditor.report import render_audit_report_pdf
from app.modules.auditor.rules import evaluate_invoice_compliance
from app.modules.cleaner.dinum_client import (
    DinumClient,
    DinumEnrichmentResult,
    PostgresSireneCacheStore,
)
from app.modules.cleaner.pipeline import compute_summary_stats
from app.modules.cleaner.validators import compute_french_tva, validate_siren
from app.storage.s3 import S3StorageClient
from app.worker.app import procrastinate_app

ENRICH_STALE_AFTER = timedelta(minutes=30)
MAX_RECOVERY_ATTEMPTS = 2

DeferFn = Callable[[str], Awaitable[None]]


def _is_enriched(row: CleanRow) -> bool:
    return bool((row.enriched_data or {}).get("dinum_enriched"))


def _needs_dinum_lookup(row: CleanRow) -> bool:
    return not _is_enriched(row) and row.status != "SIREN_SIRET_MISMATCH"


async def _reload_job_for_update(session: AsyncSession, job_id: uuid.UUID) -> Job:
    """Re-read the job from PostgreSQL under a row lock (fresh ``is_unlocked``, no stale ORM state).

    The lock is held until the caller commits, so a concurrent Stripe webhook cannot flip
    ``is_unlocked`` between this read and the final status write.
    """
    stmt = (
        select(Job)
        .where(Job.id == job_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    return (await session.execute(stmt)).scalar_one()


def _apply_dinum_result(row: CleanRow, res: DinumEnrichmentResult) -> bool:
    """Merge a DINUM result into a row. Return False when DINUM was unavailable (retry later)."""
    if res.matched_siren:
        row.matched_siren = res.matched_siren
    row.status = res.status

    if res.status == "DINUM_UNAVAILABLE":
        # Leave dinum_enriched untouched so a retry / paid pass re-attempts this row.
        return False

    enriched = dict(row.enriched_data or {})
    new_enriched: dict[str, Any] = dict(enriched)
    new_enriched["dinum_enriched"] = True
    if res.raison_sociale is not None:
        new_enriched["raison_sociale"] = res.raison_sociale
    if res.adresse is not None:
        new_enriched["adresse"] = res.adresse
    if res.confidence_score is not None:
        new_enriched["confidence_score"] = res.confidence_score

    if new_enriched.get("tva_computed") is True and res.status not in {"VALID", "FUZZY_MATCH"}:
        new_enriched["tva_intra"] = None
        new_enriched["tva_valid"] = None
        new_enriched["tva_computed"] = False
        new_enriched["tva_source"] = None
        new_enriched["tva_status"] = None
    elif (
        not new_enriched.get("tva_computed")
        and isinstance(new_enriched.get("tva_intra"), str)
        and len(new_enriched["tva_intra"]) == 13
        and res.matched_siren
        and new_enriched["tva_intra"][4:] != res.matched_siren
    ):
        new_enriched["tva_valid"] = False
        new_enriched["tva_status"] = "SIREN_MISMATCH"
        flags = list(new_enriched.get("flags") or [])
        if "TVA_SIREN_MISMATCH" not in flags:
            flags.append("TVA_SIREN_MISMATCH")
        new_enriched["flags"] = flags

    if (
        not new_enriched.get("tva_intra")
        and res.matched_siren
        and validate_siren(res.matched_siren)
        and res.status in {"VALID", "FUZZY_MATCH"}
    ):
        new_enriched["tva_intra"] = compute_french_tva(res.matched_siren)
        new_enriched["tva_valid"] = None
        new_enriched["tva_computed"] = True
        new_enriched["tva_source"] = "CALCULATED"
        new_enriched["tva_status"] = "CALCULATED_THEORETICAL"

    row.enriched_data = new_enriched
    return True


async def _lookup_row(client: DinumClient, row: CleanRow) -> DinumEnrichmentResult:
    """Direct SIREN/SIRET lookup when the identifier is reliable, else fuzzy name matching."""
    enriched = row.enriched_data or {}
    siret = enriched.get("siret")
    if (
        not enriched.get("route_to_fuzzy")
        and row.matched_siren
        and validate_siren(row.matched_siren)
    ):
        return await client.enrich_direct(
            siren=row.matched_siren,
            siret=siret if isinstance(siret, str) and len(siret) == 14 else None,
            raw_name=enriched.get("raw_name"),
            raw_address=enriched.get("raw_address"),
        )
    return await client.fuzzy_match(
        raw_name=enriched.get("raw_name"),
        postal_code=enriched.get("raw_code_postal"),
        surviving_prefix=enriched.get("surviving_prefix"),
        raw_address=enriched.get("raw_address"),
    )


def _progress_pct(job: Job, *, unlocked: bool) -> int:
    if job.total_rows <= 0:
        return job.progress_pct
    cap = 100 if unlocked or job.total_rows <= settings.free_preview_limit else 99
    return min(cap, int((job.processed_rows / job.total_rows) * 100))


async def run_enrich_csv_job(
    job_id: str,
    *,
    session_factory: async_sessionmaker[AsyncSession] = async_session_factory,
    dinum_client: DinumClient | None = None,
) -> None:
    """Enrich CSV job rows via DINUM (capped to 100 rows when locked; full when unlocked).

    The run is idempotent and race-safe against the Stripe webhook: if the job gets unlocked
    while a free-tier pass is running, the same run keeps enriching rows ``100..N`` instead of
    overwriting the unlocked job with ``PARTIAL_FREE``.
    """
    started = time.perf_counter()
    parsed_job_id = uuid.UUID(job_id)

    async with session_factory() as session:
        job = await session.get(Job, parsed_job_id)
        if job is None or job.expires_at < datetime.now(UTC) or job.status == "COMPLETED":
            return

        job.status = "RUNNING"
        job.updated_at = datetime.now(UTC)
        await session.commit()

        owns_client = dinum_client is None
        client = dinum_client or DinumClient(cache=PostgresSireneCacheStore(session))

        try:
            stmt = (
                select(CleanRow)
                .where(CleanRow.job_id == parsed_job_id)
                .order_by(CleanRow.row_index)
            )
            all_rows = list((await session.execute(stmt)).scalars().all())
            already_done = sum(1 for r in all_rows if not _needs_dinum_lookup(r))
            attempted: set[int] = set()

            while True:
                unlocked = job.is_unlocked
                target_rows = [
                    r
                    for r in all_rows
                    if r.row_index not in attempted
                    and _needs_dinum_lookup(r)
                    and (unlocked or r.row_index < settings.free_preview_limit)
                ]
                total_to_process = len(target_rows)

                for idx, row in enumerate(target_rows, start=1):
                    attempted.add(row.row_index)
                    res = await _lookup_row(client, row)
                    _apply_dinum_result(row, res)
                    job.processed_rows = already_done + len(attempted)
                    job.progress_pct = _progress_pct(job, unlocked=unlocked)

                    if idx % 5 == 0 or idx == total_to_process:
                        await session.commit()

                await session.commit()

                # Re-read is_unlocked from PostgreSQL under a row lock right before finalizing.
                job = await _reload_job_for_update(session, parsed_job_id)
                has_pending = any(
                    r.row_index not in attempted and _needs_dinum_lookup(r) for r in all_rows
                )
                if job.is_unlocked and has_pending:
                    await session.commit()  # release the row lock, then process remaining rows
                    continue

                job.summary_stats = compute_summary_stats(all_rows)
                if job.is_unlocked or job.total_rows <= settings.free_preview_limit:
                    job.is_unlocked = True
                    job.status = "COMPLETED"
                    job.progress_pct = 100
                else:
                    job.status = "PARTIAL_FREE"
                await session.commit()
                break

            log_event(
                logging.INFO,
                "enrich_csv_job_completed",
                module="worker",
                job_id=parsed_job_id,
                status=job.status,
                total_rows=job.total_rows,
                processed_rows=job.processed_rows,
                duration_ms=round((time.perf_counter() - started) * 1000, 2),
            )
        except Exception as exc:
            await session.rollback()
            failed_job = await session.get(Job, parsed_job_id)
            if failed_job is not None:
                failed_job.status = "FAILED"
                await session.commit()
            log_event(
                logging.ERROR,
                "enrich_csv_job_failed",
                module="worker",
                job_id=parsed_job_id,
                error_type=type(exc).__name__,
                duration_ms=round((time.perf_counter() - started) * 1000, 2),
            )
            raise
        finally:
            if owns_client:
                await client.aclose()


@procrastinate_app.task(name="enrich_csv_job")
async def enrich_csv_job(job_id: str) -> None:
    """Procrastinate task entrypoint for CSV/Excel DINUM enrichment."""
    await run_enrich_csv_job(job_id)


async def defer_enrich_csv_job(job_id: str) -> None:
    """Enqueue CSV enrichment; the per-job lock serializes runs so they never overlap."""
    await enrich_csv_job.configure(lock=f"csv:{job_id}").defer_async(job_id=job_id)


async def run_audit_pdf_job(
    job_id: str,
    *,
    session_factory: async_sessionmaker[AsyncSession] = async_session_factory,
    s3_client: S3StorageClient | None = None,
    branding_s3_client: S3StorageClient | None = None,
    extractor: InvoiceLLMExtractor | None = None,
) -> None:
    """Run PDF ingestion, LLM extraction, deterministic CGI rules, and WeasyPrint report."""
    started = time.perf_counter()
    parsed_job_id = uuid.UUID(job_id)
    storage = s3_client or S3StorageClient()
    branding_storage = branding_s3_client or S3StorageClient(
        default_bucket=settings.s3_branding_bucket
    )
    active_extractor = extractor or get_invoice_extractor()

    async with session_factory() as session:
        job = await session.get(Job, parsed_job_id)
        if job is None or job.expires_at < datetime.now(UTC) or job.status == "COMPLETED":
            return

        job.status = "RUNNING"
        job.progress_pct = 15
        await session.commit()

        try:
            if not job.input_s3_key:
                raise ValueError("Clé S3 du PDF source manquante.")

            raw_bytes = await storage.get_object(job.input_s3_key)
            pages = await asyncio.to_thread(extract_pdf_pages, raw_bytes)
            job.total_rows = len(pages)
            job.progress_pct = 35
            await session.commit()

            extraction = await active_extractor.extract(pages)
            job.processed_rows = len(pages)
            job.progress_pct = 65
            await session.commit()

            evaluation = evaluate_invoice_compliance(extraction)
            job.progress_pct = 80
            await session.commit()

            cabinet_name: str | None = None
            logo_bytes: bytes | None = None
            if job.workspace_id is not None:
                workspace = await session.get(Workspace, job.workspace_id)
                if (
                    workspace is not None
                    and workspace.pass_tier == "CABINET"
                    and workspace.expires_at is not None
                    and workspace.expires_at > datetime.now(UTC)
                ):
                    cabinet_name = workspace.name
                    if workspace.logo_s3_key:
                        try:
                            logo_bytes = await branding_storage.get_object(workspace.logo_s3_key)
                        except Exception:
                            logo_bytes = None

            report_pdf = await asyncio.to_thread(
                render_audit_report_pdf,
                job_id=parsed_job_id,
                extraction=extraction,
                evaluation=evaluation,
                cabinet_name=cabinet_name,
                logo_bytes=logo_bytes,
            )

            report_s3_key = f"jobs/{parsed_job_id}/audit_report.pdf"
            await storage.put_object(
                key=report_s3_key,
                data=report_pdf,
                content_type="application/pdf",
            )

            audit_report = AuditReport(
                job_id=parsed_job_id,
                extracted_json=extraction.model_dump(mode="json"),
                rule_results=evaluation.model_dump(mode="json"),
                report_s3_key=report_s3_key,
            )
            session.add(audit_report)

            job.status = "COMPLETED"
            job.progress_pct = 100
            job.summary_stats = {
                "overall_score": evaluation.overall_score,
                "green_count": evaluation.green_count,
                "amber_count": evaluation.amber_count,
                "red_count": evaluation.red_count,
                "page_count": len(pages),
            }
            await session.commit()

            log_event(
                logging.INFO,
                "audit_pdf_job_completed",
                module="worker",
                job_id=parsed_job_id,
                status=job.status,
                page_count=len(pages),
                overall_score=evaluation.overall_score,
                duration_ms=round((time.perf_counter() - started) * 1000, 2),
            )
        except Exception as exc:
            await session.rollback()
            failed_job = await session.get(Job, parsed_job_id)
            if failed_job is not None:
                failed_job.status = "FAILED"
                await session.commit()
            log_event(
                logging.ERROR,
                "audit_pdf_job_failed",
                module="worker",
                job_id=parsed_job_id,
                error_type=type(exc).__name__,
                duration_ms=round((time.perf_counter() - started) * 1000, 2),
            )
            raise


@procrastinate_app.task(name="audit_pdf_job")
async def audit_pdf_job(job_id: str) -> None:
    """Procrastinate task entrypoint for PDF invoice compliance audit."""
    await run_audit_pdf_job(job_id)


async def defer_audit_pdf_job(job_id: str) -> None:
    """Enqueue a PDF audit; the per-job lock prevents duplicate concurrent runs."""
    await audit_pdf_job.configure(lock=f"pdf:{job_id}").defer_async(job_id=job_id)


async def purge_job_data(
    session: AsyncSession,
    job: Job,
    storage: S3StorageClient,
) -> bool:
    """Delete associated S3 objects first, then child rows and the job row.

    Returns True on success, False if an unexpected S3 deletion error occurred.
    """
    raw_keys: list[str] = []
    if job.input_s3_key:
        raw_keys.append(job.input_s3_key)
    if job.output_s3_key:
        raw_keys.append(job.output_s3_key)

    report_keys = (
        (
            await session.execute(
                select(AuditReport.report_s3_key).where(
                    AuditReport.job_id == job.id,
                    AuditReport.report_s3_key.is_not(None),
                )
            )
        )
        .scalars()
        .all()
    )
    raw_keys.extend(k for k in report_keys if k)
    keys = list(dict.fromkeys(raw_keys))

    for key in keys:
        try:
            await storage.delete_object(key)
        except Exception as exc:
            log_event(
                logging.WARNING,
                "purge_s3_delete_failed",
                module="worker",
                job_id=job.id,
                error_type=type(exc).__name__,
            )
            return False

    await session.execute(delete(CleanRow).where(CleanRow.job_id == job.id))
    await session.execute(delete(AuditReport).where(AuditReport.job_id == job.id))
    await session.delete(job)
    return True


async def run_purge_expired_data(
    *,
    session_factory: async_sessionmaker[AsyncSession] = async_session_factory,
    s3_client: S3StorageClient | None = None,
) -> dict[str, int]:
    """Delete expired S3 objects first, then expired jobs and magic_links (Doc 3 §4.1)."""
    storage = s3_client or S3StorageClient()
    purged_jobs = 0
    skipped_jobs = 0

    async with session_factory() as session:
        now = datetime.now(UTC)
        expired_jobs = list(
            (await session.execute(select(Job).where(Job.expires_at < now))).scalars().all()
        )

        for job in expired_jobs:
            if await purge_job_data(session, job, storage):
                purged_jobs += 1
            else:
                skipped_jobs += 1

        ml_result = await session.execute(delete(MagicLink).where(MagicLink.expires_at < now))
        purged_magic_links = int(ml_result.rowcount or 0)
        await session.commit()

    log_event(
        logging.INFO,
        "purge_expired_data_completed",
        module="worker",
        purged_jobs=purged_jobs,
        skipped_jobs=skipped_jobs,
        purged_magic_links=purged_magic_links,
    )
    return {
        "purged_jobs": purged_jobs,
        "skipped_jobs": skipped_jobs,
        "purged_magic_links": purged_magic_links,
    }


@procrastinate_app.periodic(cron="0 * * * *")
@procrastinate_app.task(name="purge_expired_data")
async def purge_expired_data(timestamp: int) -> None:
    """Hourly Procrastinate periodic task for 24h GDPR purge."""
    _ = timestamp
    await run_purge_expired_data()


async def run_recover_stale_jobs(
    *,
    session_factory: async_sessionmaker[AsyncSession] = async_session_factory,
    enqueue_csv: DeferFn | None = None,
    enqueue_pdf: DeferFn | None = None,
    now: datetime | None = None,
) -> dict[str, int]:
    """Re-enqueue or fail jobs stuck in RUNNING for > 30 min (worker crash / lost task).

    The ``jobs.updated_at`` heartbeat is bumped by every worker commit, so a healthy long-running
    enrichment is never considered stale. Each job is retried at most ``MAX_RECOVERY_ATTEMPTS``
    times before being marked FAILED so users are never stuck forever.
    """
    current = now or datetime.now(UTC)
    csv_defer = enqueue_csv or defer_enrich_csv_job
    pdf_defer = enqueue_pdf or defer_audit_pdf_job
    requeued: list[tuple[uuid.UUID, str]] = []
    failed = 0

    async with session_factory() as session:
        stmt = select(Job).where(
            Job.status == "RUNNING",
            Job.updated_at < current - ENRICH_STALE_AFTER,
            Job.expires_at > current,
            Job.job_type.in_(("CSV_CLEAN", "PDF_AUDIT")),
        )
        for job in (await session.execute(stmt)).scalars().all():
            stats = dict(job.summary_stats or {})
            attempts = int(stats.get("recovery_attempts", 0))
            if attempts >= MAX_RECOVERY_ATTEMPTS:
                job.status = "FAILED"
                failed += 1
                continue
            stats["recovery_attempts"] = attempts + 1
            job.summary_stats = stats
            job.updated_at = current
            requeued.append((job.id, job.job_type))
        await session.commit()

    enqueued = 0
    for stale_id, job_type in requeued:
        try:
            await (csv_defer if job_type == "CSV_CLEAN" else pdf_defer)(str(stale_id))
            enqueued += 1
        except Exception as exc:
            log_event(
                logging.ERROR,
                "stale_job_requeue_failed",
                module="worker",
                job_id=stale_id,
                error_type=type(exc).__name__,
            )

    log_event(
        logging.WARNING if (requeued or failed) else logging.INFO,
        "recover_stale_jobs_completed",
        module="worker",
        row_count=enqueued,
        skipped_jobs=failed,
    )
    return {"requeued": enqueued, "failed": failed}


@procrastinate_app.periodic(cron="*/10 * * * *")
@procrastinate_app.task(name="recover_stale_jobs")
async def recover_stale_jobs(timestamp: int) -> None:
    """Every 10 minutes: recover jobs stuck in RUNNING for more than 30 minutes."""
    _ = timestamp
    await run_recover_stale_jobs()
