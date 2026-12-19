"""Procrastinate tasks: DINUM enrichment worker and hourly 24h GDPR purge."""

from __future__ import annotations

import logging
import time
import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.config import settings
from app.core.logging import log_event
from app.db.models import AuditReport, CleanRow, Job, MagicLink
from app.db.session import async_session_factory
from app.modules.cleaner.dinum_client import DinumClient, PostgresSireneCacheStore
from app.modules.cleaner.pipeline import compute_summary_stats
from app.modules.cleaner.validators import compute_french_tva, validate_siren
from app.storage.s3 import S3StorageClient
from app.worker.app import procrastinate_app


async def run_enrich_csv_job(
    job_id: str,
    *,
    session_factory: async_sessionmaker[AsyncSession] = async_session_factory,
    dinum_client: DinumClient | None = None,
) -> None:
    """Enrich CSV job rows via DINUM (capped to 15 rows when locked; full when unlocked)."""
    started = time.perf_counter()
    parsed_job_id = uuid.UUID(job_id)

    async with session_factory() as session:
        job = await session.get(Job, parsed_job_id)
        if job is None or job.expires_at < datetime.now(UTC):
            return

        job.status = "RUNNING"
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

            if job.is_unlocked:
                target_rows = [
                    r for r in all_rows if not (r.enriched_data or {}).get("dinum_enriched")
                ]
            else:
                target_rows = [
                    r
                    for r in all_rows
                    if r.row_index < settings.free_preview_limit
                    and not (r.enriched_data or {}).get("dinum_enriched")
                ]

            already_done = sum(1 for r in all_rows if (r.enriched_data or {}).get("dinum_enriched"))
            total_to_process = len(target_rows)

            for idx, row in enumerate(target_rows, start=1):
                enriched = dict(row.enriched_data or {})
                route_to_fuzzy = bool(enriched.get("route_to_fuzzy"))
                siret = enriched.get("siret")
                raw_name = enriched.get("raw_name")
                raw_address = enriched.get("raw_address")
                raw_cp = enriched.get("raw_code_postal")

                if not route_to_fuzzy and row.matched_siren and validate_siren(row.matched_siren):
                    res = await client.enrich_direct(
                        siren=row.matched_siren,
                        siret=siret if isinstance(siret, str) and len(siret) == 14 else None,
                        raw_name=raw_name,
                        raw_address=raw_address,
                    )
                else:
                    res = await client.fuzzy_match(
                        raw_name=raw_name,
                        postal_code=raw_cp,
                        surviving_prefix=enriched.get("surviving_prefix"),
                        raw_address=raw_address,
                    )

                if res.matched_siren:
                    row.matched_siren = res.matched_siren
                row.status = res.status

                new_enriched: dict[str, Any] = dict(enriched)
                new_enriched["dinum_enriched"] = True
                if res.raison_sociale is not None:
                    new_enriched["raison_sociale"] = res.raison_sociale
                if res.adresse is not None:
                    new_enriched["adresse"] = res.adresse
                if res.confidence_score is not None:
                    new_enriched["confidence_score"] = res.confidence_score

                if new_enriched.get("tva_computed") is True and res.status not in {
                    "VALID",
                    "FUZZY_MATCH",
                }:
                    new_enriched["tva_intra"] = None
                    new_enriched["tva_valid"] = None
                    new_enriched["tva_computed"] = False
                elif (
                    not new_enriched.get("tva_computed")
                    and isinstance(new_enriched.get("tva_intra"), str)
                    and len(new_enriched["tva_intra"]) == 13
                    and res.matched_siren
                    and new_enriched["tva_intra"][4:] != res.matched_siren
                ):
                    new_enriched["tva_valid"] = False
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
                    new_enriched["tva_valid"] = True
                    new_enriched["tva_computed"] = True

                row.enriched_data = new_enriched
                job.processed_rows = already_done + idx
                if job.total_rows > 0:
                    job.progress_pct = min(
                        99
                        if not job.is_unlocked and job.total_rows > settings.free_preview_limit
                        else 100,
                        int((job.processed_rows / job.total_rows) * 100),
                    )

                if idx % 5 == 0 or idx == total_to_process:
                    await session.commit()

            job.summary_stats = compute_summary_stats(all_rows)
            if job.is_unlocked:
                job.status = "COMPLETED"
                job.progress_pct = 100
            else:
                job.status = "PARTIAL_FREE"
            await session.commit()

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
            keys: list[str] = []
            if job.input_s3_key:
                keys.append(job.input_s3_key)
            if job.output_s3_key:
                keys.append(job.output_s3_key)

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
            keys.extend(k for k in report_keys if k)

            s3_ok = True
            for key in keys:
                try:
                    await storage.delete_object(key)
                except Exception as exc:
                    s3_ok = False
                    skipped_jobs += 1
                    log_event(
                        logging.WARNING,
                        "purge_s3_delete_failed",
                        module="worker",
                        job_id=job.id,
                        error_type=type(exc).__name__,
                    )
                    break

            if s3_ok:
                await session.delete(job)
                purged_jobs += 1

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
