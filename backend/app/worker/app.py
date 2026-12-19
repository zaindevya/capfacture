"""Procrastinate application instance configured on PostgreSQL."""

from __future__ import annotations

import procrastinate

from app.config import settings

procrastinate_app = procrastinate.App(
    connector=procrastinate.PsycopgConnector(conninfo=settings.procrastinate_database_url),
    import_paths=["app.worker.tasks"],
)


async def ensure_procrastinate_schema() -> None:
    """Ensure Procrastinate PostgreSQL tables exist."""
    async with procrastinate_app.open_async():
        await procrastinate_app.schema_manager.apply_schema_async()
