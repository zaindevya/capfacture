"""FastAPI application entrypoint."""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.jobs import router as jobs_router
from app.db.session import get_db

app = FastAPI(title="Facture Pre-Flight API", version="0.1.0")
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
