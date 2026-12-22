"""FastAPI application entrypoint."""

from __future__ import annotations

from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.audits import router as audits_router
from app.api.v1.auth import router as auth_router
from app.api.v1.billing import router as billing_router
from app.api.v1.cabinet import router as cabinet_router
from app.api.v1.facturx import router as facturx_router
from app.api.v1.jobs import router as jobs_router
from app.config import settings
from app.db.session import get_db
from app.worker.app import procrastinate_app


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Keep the Procrastinate connection pool open for the API process lifetime."""
    async with procrastinate_app.open_async():
        yield


app = FastAPI(title="TiersCheck API", version="0.1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in settings.frontend_origin.split(",") if o.strip()],
    allow_credentials=True,
    allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Accept"],
    expose_headers=[
        "Content-Disposition",
        "X-Annuaire-Included-Sirens",
        "X-Annuaire-Excluded-Rows",
    ],
)


@app.middleware("http")
async def add_security_headers(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    """Attach defensive HTTP headers to every API response."""
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "no-referrer")
    response.headers.setdefault("Cache-Control", "no-store")
    return response


app.include_router(audits_router)
app.include_router(auth_router)
app.include_router(billing_router)
app.include_router(cabinet_router)
app.include_router(facturx_router)
app.include_router(jobs_router)


@app.get("/health")
async def health(db: Annotated[AsyncSession, Depends(get_db)]) -> dict[str, str]:
    """Check API and PostgreSQL connectivity."""
    try:
        await db.execute(text("SELECT 1"))
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail="Base de données indisponible.",
        ) from exc
    return {"status": "ok", "database": "ok"}
