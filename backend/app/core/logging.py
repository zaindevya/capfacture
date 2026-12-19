"""Structured JSON logging with strict zero-PII enforcement (SWE-SEC-001)."""

from __future__ import annotations

import json
import logging
from typing import Any

_logger = logging.getLogger("capfacture")
if not _logger.handlers:
    _handler = logging.StreamHandler()
    _handler.setFormatter(logging.Formatter("%(message)s"))
    _logger.addHandler(_handler)
    _logger.setLevel(logging.INFO)

_ALLOWED_FIELDS = frozenset(
    {
        "event",
        "module",
        "job_id",
        "status",
        "row_count",
        "total_rows",
        "processed_rows",
        "duration_ms",
        "purged_jobs",
        "purged_magic_links",
        "skipped_jobs",
        "matched",
        "unmatched",
        "error_type",
        "page_count",
        "overall_score",
        "workspace_id",
        "folder_id",
        "event_id",
        "event_type",
        "plan",
        "reason",
        "job_type",
        "action",
    }
)


def log_event(level: int, event: str, **fields: Any) -> None:
    """Emit a structured JSON log line containing only whitelisted non-PII metadata."""
    payload: dict[str, Any] = {"event": event}
    for key, value in fields.items():
        if key in _ALLOWED_FIELDS and value is not None:
            payload[key] = str(value) if key == "job_id" else value
    _logger.log(level, json.dumps(payload, ensure_ascii=False))
