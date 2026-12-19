"""SQLAlchemy 2.0 ORM models matching Doc 3 §4 DDL verbatim."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class Workspace(Base):
    """Cabinet or organization workspace."""

    __tablename__ = "workspaces"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    name: Mapped[str] = mapped_column(Text, nullable=False)
    pass_tier: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("'NONE'"))
    logo_s3_key: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    users: Mapped[list[User]] = relationship(
        back_populates="workspace", cascade="all, delete-orphan"
    )
    client_folders: Mapped[list[ClientFolder]] = relationship(
        back_populates="workspace", cascade="all, delete-orphan"
    )
    jobs: Mapped[list[Job]] = relationship(back_populates="workspace", cascade="all, delete-orphan")


class User(Base):
    """Authenticated cabinet user."""

    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    workspace_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False
    )
    email: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )

    workspace: Mapped[Workspace] = relationship(back_populates="users")
    magic_links: Mapped[list[MagicLink]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )


class MagicLink(Base):
    """Single-use passwordless login token."""

    __tablename__ = "magic_links"

    token_hash: Mapped[str] = mapped_column(Text, primary_key=True)
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    user: Mapped[User] = relationship(back_populates="magic_links")


class ClientFolder(Base):
    """Client dossier within a cabinet workspace."""

    __tablename__ = "client_folders"
    __table_args__ = (Index("idx_client_folders_workspace", "workspace_id"),)

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    workspace_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False
    )
    company_name: Mapped[str] = mapped_column(Text, nullable=False)
    siren: Mapped[str | None] = mapped_column(String(9), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )

    workspace: Mapped[Workspace] = relationship(back_populates="client_folders")
    jobs: Mapped[list[Job]] = relationship(back_populates="client_folder")


class Job(Base):
    """Processing job (CSV clean, PDF audit, Factur-X gen/val)."""

    __tablename__ = "jobs"
    __table_args__ = (
        CheckConstraint(
            "job_type IN ('CSV_CLEAN', 'PDF_AUDIT', 'FACTURX_GEN', 'FACTURX_VAL')",
            name="jobs_job_type_check",
        ),
        CheckConstraint(
            "status IN ('PENDING', 'RUNNING', 'PARTIAL_FREE', 'COMPLETED', 'FAILED')",
            name="jobs_status_check",
        ),
        CheckConstraint(
            "workspace_id IS NOT NULL OR anon_session_token IS NOT NULL",
            name="jobs_tenant_chk",
        ),
        Index("idx_jobs_expires_at", "expires_at"),
        Index(
            "idx_jobs_running_updated_at",
            "updated_at",
            postgresql_where=text("status = 'RUNNING'"),
        ),
        Index(
            "idx_jobs_anon_token",
            "anon_session_token",
            postgresql_where=text("anon_session_token IS NOT NULL"),
        ),
        Index(
            "idx_jobs_workspace",
            "workspace_id",
            postgresql_where=text("workspace_id IS NOT NULL"),
        ),
        Index(
            "idx_jobs_client_folder",
            "client_folder_id",
            postgresql_where=text("client_folder_id IS NOT NULL"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    workspace_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=True
    )
    client_folder_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("client_folders.id", ondelete="SET NULL"), nullable=True
    )
    anon_session_token: Mapped[str | None] = mapped_column(Text, nullable=True)
    job_type: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("'PENDING'"))
    progress_pct: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    total_rows: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    processed_rows: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    summary_stats: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )
    is_unlocked: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("FALSE"))
    input_s3_key: Mapped[str | None] = mapped_column(Text, nullable=True)
    output_s3_key: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("(now() + INTERVAL '24 hours')"),
    )
    # Worker heartbeat: bumped by every ORM UPDATE (stale-RUNNING job recovery relies on it).
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("now()"),
        onupdate=func.now(),
    )

    workspace: Mapped[Workspace | None] = relationship(back_populates="jobs")
    client_folder: Mapped[ClientFolder | None] = relationship(back_populates="jobs")
    clean_rows: Mapped[list[CleanRow]] = relationship(
        back_populates="job", cascade="all, delete-orphan"
    )
    audit_reports: Mapped[list[AuditReport]] = relationship(
        back_populates="job", cascade="all, delete-orphan"
    )


class CleanRow(Base):
    """Single row of a CSV/Excel cleaning job."""

    __tablename__ = "clean_rows"
    __table_args__ = (
        UniqueConstraint("job_id", "row_index", name="clean_rows_job_id_row_index_key"),
        Index("idx_clean_rows_job_siren", "job_id", "matched_siren"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    job_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False
    )
    row_index: Mapped[int] = mapped_column(Integer, nullable=False)
    matched_siren: Mapped[str | None] = mapped_column(String(9), nullable=True)
    raw_data: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    enriched_data: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    status: Mapped[str] = mapped_column(Text, nullable=False)

    job: Mapped[Job] = relationship(back_populates="clean_rows")


class AuditReport(Base):
    """PDF compliance audit output."""

    __tablename__ = "audit_reports"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    job_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False
    )
    extracted_json: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    rule_results: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    report_s3_key: Mapped[str | None] = mapped_column(Text, nullable=True)

    job: Mapped[Job] = relationship(back_populates="audit_reports")


class SireneCache(Base):
    """30-day cache of public DINUM SIRENE payloads."""

    __tablename__ = "sirene_cache"

    siren: Mapped[str] = mapped_column(String(9), primary_key=True)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    statut_diffusion: Mapped[str] = mapped_column(String(1), nullable=False)
    cached_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )


class StripeEvent(Base):
    """Idempotency log for processed Stripe webhooks."""

    __tablename__ = "stripe_events"

    event_id: Mapped[str] = mapped_column(Text, primary_key=True)
    processed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )
