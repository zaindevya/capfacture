"""Initial CapFacture schema matching Doc 3 §4 DDL verbatim.

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-19 16:15:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0001_initial_schema"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "workspaces",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("pass_tier", sa.Text(), server_default=sa.text("'NONE'"), nullable=False),
        sa.Column("logo_s3_key", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "users",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("workspace_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("email", sa.Text(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["workspace_id"], ["workspaces.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("email"),
    )

    op.create_table(
        "magic_links",
        sa.Column("token_hash", sa.Text(), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("token_hash"),
    )

    op.create_table(
        "client_folders",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("workspace_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("company_name", sa.Text(), nullable=False),
        sa.Column("siren", sa.String(length=9), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["workspace_id"], ["workspaces.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("idx_client_folders_workspace", "client_folders", ["workspace_id"])

    op.create_table(
        "jobs",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("workspace_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("client_folder_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("anon_session_token", sa.Text(), nullable=True),
        sa.Column("job_type", sa.Text(), nullable=False),
        sa.Column("status", sa.Text(), server_default=sa.text("'PENDING'"), nullable=False),
        sa.Column("progress_pct", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("total_rows", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("processed_rows", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column(
            "summary_stats",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
        sa.Column("is_unlocked", sa.Boolean(), server_default=sa.text("FALSE"), nullable=False),
        sa.Column("input_s3_key", sa.Text(), nullable=True),
        sa.Column("output_s3_key", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "expires_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("(now() + INTERVAL '24 hours')"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "job_type IN ('CSV_CLEAN', 'PDF_AUDIT', 'FACTURX_GEN', 'FACTURX_VAL')",
            name="jobs_job_type_check",
        ),
        sa.CheckConstraint(
            "status IN ('PENDING', 'RUNNING', 'PARTIAL_FREE', 'COMPLETED', 'FAILED')",
            name="jobs_status_check",
        ),
        sa.CheckConstraint(
            "workspace_id IS NOT NULL OR anon_session_token IS NOT NULL",
            name="jobs_tenant_chk",
        ),
        sa.ForeignKeyConstraint(["client_folder_id"], ["client_folders.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["workspace_id"], ["workspaces.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("idx_jobs_expires_at", "jobs", ["expires_at"])
    op.create_index(
        "idx_jobs_anon_token",
        "jobs",
        ["anon_session_token"],
        postgresql_where=sa.text("anon_session_token IS NOT NULL"),
    )
    op.create_index(
        "idx_jobs_workspace",
        "jobs",
        ["workspace_id"],
        postgresql_where=sa.text("workspace_id IS NOT NULL"),
    )
    op.create_index(
        "idx_jobs_client_folder",
        "jobs",
        ["client_folder_id"],
        postgresql_where=sa.text("client_folder_id IS NOT NULL"),
    )

    op.create_table(
        "clean_rows",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("job_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("row_index", sa.Integer(), nullable=False),
        sa.Column("matched_siren", sa.String(length=9), nullable=True),
        sa.Column("raw_data", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("enriched_data", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("status", sa.Text(), nullable=False),
        sa.ForeignKeyConstraint(["job_id"], ["jobs.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("job_id", "row_index", name="clean_rows_job_id_row_index_key"),
    )
    op.create_index("idx_clean_rows_job_siren", "clean_rows", ["job_id", "matched_siren"])

    op.create_table(
        "audit_reports",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("job_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("extracted_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("rule_results", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("report_s3_key", sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(["job_id"], ["jobs.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "sirene_cache",
        sa.Column("siren", sa.String(length=9), nullable=False),
        sa.Column("payload", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("statut_diffusion", sa.String(length=1), nullable=False),
        sa.Column(
            "cached_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("siren"),
    )

    op.create_table(
        "stripe_events",
        sa.Column("event_id", sa.Text(), nullable=False),
        sa.Column(
            "processed_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("event_id"),
    )


def downgrade() -> None:
    op.drop_table("stripe_events")
    op.drop_table("sirene_cache")
    op.drop_table("audit_reports")
    op.drop_index("idx_clean_rows_job_siren", table_name="clean_rows")
    op.drop_table("clean_rows")
    op.drop_index("idx_jobs_client_folder", table_name="jobs")
    op.drop_index("idx_jobs_workspace", table_name="jobs")
    op.drop_index("idx_jobs_anon_token", table_name="jobs")
    op.drop_index("idx_jobs_expires_at", table_name="jobs")
    op.drop_table("jobs")
    op.drop_index("idx_client_folders_workspace", table_name="client_folders")
    op.drop_table("client_folders")
    op.drop_table("magic_links")
    op.drop_table("users")
    op.drop_table("workspaces")
