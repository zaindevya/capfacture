"""Cabinet workspace endpoints: client folders and white-label branding (SWE-WRK-002)."""

from __future__ import annotations

import logging
from datetime import UTC, datetime
from typing import Annotated, Any

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from pydantic import BaseModel, field_validator
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.core.logging import log_event
from app.core.security import AuthContext, require_active_cabinet
from app.db.models import ClientFolder, Job
from app.db.session import get_db
from app.modules.cleaner.validators import validate_siren
from app.storage.s3 import S3StorageClient

router = APIRouter(prefix="/api/v1", tags=["cabinet"])

_PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
_JPEG_MAGIC = b"\xff\xd8\xff"


def get_branding_s3_client() -> S3StorageClient:
    """Dependency returning the S3 client configured for the branding bucket."""
    return S3StorageClient(default_bucket=settings.s3_branding_bucket)


def detect_logo_format(data: bytes) -> tuple[str, str] | None:
    """Validate PNG or JPEG magic bytes and return (extension, content_type)."""
    if data.startswith(_PNG_MAGIC):
        return ("png", "image/png")
    if data.startswith(_JPEG_MAGIC):
        return ("jpg", "image/jpeg")
    return None


class CreateFolderRequest(BaseModel):
    """Payload to create a client folder inside an active cabinet workspace."""

    company_name: str
    siren: str | None = None

    @field_validator("company_name")
    @classmethod
    def _validate_company_name(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned or len(cleaned) > 200:
            raise ValueError("Le nom de l'entreprise doit contenir entre 1 et 200 caractères.")
        return cleaned

    @field_validator("siren")
    @classmethod
    def _validate_siren(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.replace(" ", "").strip()
        if not cleaned:
            return None
        if not validate_siren(cleaned):
            raise ValueError("Le numéro SIREN fourni est invalide (9 chiffres Luhn requis).")
        return cleaned


@router.get("/folders", status_code=200)
async def list_folders(
    auth: Annotated[AuthContext, Depends(require_active_cabinet)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> dict[str, Any]:
    """List client folders in the authenticated cabinet workspace."""
    folders = list(
        (
            await db.execute(
                select(ClientFolder)
                .where(ClientFolder.workspace_id == auth.workspace.id)
                .order_by(ClientFolder.created_at.desc())
            )
        )
        .scalars()
        .all()
    )

    now = datetime.now(UTC)
    jobs_stmt = (
        select(Job)
        .where(
            Job.workspace_id == auth.workspace.id,
            Job.client_folder_id.is_not(None),
            Job.expires_at > now,
        )
        .order_by(Job.created_at.desc())
    )
    jobs = list((await db.execute(jobs_stmt)).scalars().all())
    jobs_by_folder: dict[str, list[dict[str, Any]]] = {}
    for job in jobs:
        fid = str(job.client_folder_id)
        jobs_by_folder.setdefault(fid, []).append(
            {
                "id": str(job.id),
                "job_type": job.job_type,
                "status": job.status,
                "total_rows": job.total_rows,
                "created_at": job.created_at.isoformat(),
            }
        )

    return {
        "folders": [
            {
                "id": str(folder.id),
                "company_name": folder.company_name,
                "siren": folder.siren.strip() if folder.siren else None,
                "created_at": folder.created_at.isoformat(),
                "jobs": jobs_by_folder.get(str(folder.id), [])[:5],
            }
            for folder in folders
        ]
    }


@router.post("/folders", status_code=201)
async def create_folder(
    payload: CreateFolderRequest,
    auth: Annotated[AuthContext, Depends(require_active_cabinet)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> dict[str, Any]:
    """Create a client folder in the authenticated cabinet workspace."""
    folder = ClientFolder(
        workspace_id=auth.workspace.id,
        company_name=payload.company_name,
        siren=payload.siren,
    )
    db.add(folder)
    await db.commit()
    await db.refresh(folder)

    log_event(
        logging.INFO,
        "client_folder_created",
        module="cabinet",
        workspace_id=str(auth.workspace.id),
        folder_id=str(folder.id),
    )
    return {
        "id": str(folder.id),
        "company_name": folder.company_name,
        "siren": folder.siren.strip() if folder.siren else None,
        "created_at": folder.created_at.isoformat(),
        "jobs": [],
    }


@router.post("/workspace/branding", status_code=200)
async def upload_workspace_branding(
    file: Annotated[UploadFile, File(...)],
    auth: Annotated[AuthContext, Depends(require_active_cabinet)],
    db: Annotated[AsyncSession, Depends(get_db)],
    s3: Annotated[S3StorageClient, Depends(get_branding_s3_client)],
) -> dict[str, Any]:
    """Upload a cabinet PNG/JPG logo (<= 2 MB) to the non-expiring branding bucket."""
    limit = settings.max_logo_bytes
    data = await file.read(limit + 1)
    if len(data) == 0:
        raise HTTPException(status_code=400, detail="Le fichier image est vide.")
    if len(data) > limit:
        raise HTTPException(
            status_code=413,
            detail="Le logo dépasse la taille maximale autorisée de 2 Mo.",
        )

    detected = detect_logo_format(data)
    if detected is None:
        raise HTTPException(
            status_code=400,
            detail="Format de logo invalide. Veuillez importer une image PNG ou JPEG.",
        )

    ext, content_type = detected
    s3_key = f"workspaces/{auth.workspace.id}/logo.{ext}"

    await s3.ensure_bucket_exists(bucket=settings.s3_branding_bucket, apply_24h_lifecycle=False)
    await s3.put_object(
        key=s3_key,
        data=data,
        content_type=content_type,
        bucket=settings.s3_branding_bucket,
    )

    auth.workspace.logo_s3_key = s3_key
    await db.commit()

    log_event(
        logging.INFO,
        "workspace_branding_updated",
        module="cabinet",
        workspace_id=str(auth.workspace.id),
    )
    return {
        "has_logo": True,
        "message": "Logo du cabinet enregistré.",
    }
