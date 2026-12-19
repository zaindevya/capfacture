"""Add jobs.updated_at worker heartbeat for stale RUNNING job recovery.

Revision ID: 0002_job_heartbeat
Revises: 0001_initial_schema
Create Date: 2026-12-19 22:00:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0002_job_heartbeat"
down_revision: str | None = "0001_initial_schema"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "jobs",
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )
    op.create_index(
        "idx_jobs_running_updated_at",
        "jobs",
        ["updated_at"],
        postgresql_where=sa.text("status = 'RUNNING'"),
    )


def downgrade() -> None:
    op.drop_index("idx_jobs_running_updated_at", table_name="jobs")
    op.drop_column("jobs", "updated_at")
