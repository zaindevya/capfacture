"""White-labeled executive French PDF audit report generator (SWE-WRK-002, SWE-NFR-001)."""

from __future__ import annotations

import base64
import uuid
from datetime import UTC, datetime
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape
from weasyprint import HTML

from app.api.v1.cabinet import detect_logo_format
from app.modules.auditor.extractor import InvoiceExtraction
from app.modules.auditor.rules import AuditEvaluation

_TEMPLATES_DIR = Path(__file__).resolve().parent / "templates"
_JINJA_ENV = Environment(
    loader=FileSystemLoader(str(_TEMPLATES_DIR)),
    autoescape=select_autoescape(["html", "xml"]),
)


def _build_logo_data_uri(logo_bytes: bytes | None) -> str | None:
    if not logo_bytes:
        return None
    detected = detect_logo_format(logo_bytes)
    if detected is None:
        return None
    _, content_type = detected
    encoded = base64.b64encode(logo_bytes).decode("ascii")
    return f"data:{content_type};base64,{encoded}"


def render_audit_report_pdf(
    *,
    job_id: uuid.UUID,
    extraction: InvoiceExtraction,
    evaluation: AuditEvaluation,
    cabinet_name: str | None = None,
    logo_bytes: bytes | None = None,
) -> bytes:
    """Render a sober French compliance audit PDF report (white-labeled when cabinet is active)."""
    template = _JINJA_ENV.get_template("audit_report.html")
    rules_2027 = [r for r in evaluation.rules if r.category == "MENTIONS_2027"]
    rules_b2b = [r for r in evaluation.rules if r.category == "MENTIONS_B2B"]

    html_content = template.render(
        short_job_id=str(job_id)[:8],
        audit_date_fr=datetime.now(UTC).strftime("%d/%m/%Y"),
        extraction=extraction,
        evaluation=evaluation,
        rules_2027=rules_2027,
        rules_b2b=rules_b2b,
        cabinet_name=cabinet_name,
        logo_data_uri=_build_logo_data_uri(logo_bytes),
    )
    return HTML(string=html_content).write_pdf()
