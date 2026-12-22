"""Procrastinate application instance configured on PostgreSQL."""

from __future__ import annotations

from collections.abc import Awaitable, Callable

import procrastinate

from app.config import settings

procrastinate_app = procrastinate.App(
    connector=procrastinate.PsycopgConnector(conninfo=settings.procrastinate_database_url),
    import_paths=["app.worker.tasks"],
)


async def with_procrastinate_app[T](fn: Callable[[], Awaitable[T]]) -> T:
    """Run ``fn`` using the open Procrastinate pool, opening transiently only if closed."""
    try:
        _ = procrastinate_app.connector.pool
    except procrastinate.exceptions.AppNotOpen:
        async with procrastinate_app.open_async():
            return await fn()
    return await fn()


async def ensure_procrastinate_schema() -> bool:
    """Apply the Procrastinate schema once; return True when it was applied, False if present.

    ``procrastinate schema --apply`` is NOT idempotent (plain ``CREATE TYPE``), so a re-run on
    every deploy would crash the init container. We probe for ``procrastinate_jobs`` first.
    """
    async with procrastinate_app.open_async():
        row = await procrastinate_app.connector.execute_query_one_async(
            "SELECT to_regclass('public.procrastinate_jobs') IS NOT NULL AS present"
        )
        if row["present"]:
            return False
        await procrastinate_app.schema_manager.apply_schema_async()
        return True
