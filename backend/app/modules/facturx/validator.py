"""3-stage Factur-X 1.10 validator: Container -> XSD -> Schematron (SWE-FTX-002)."""

from __future__ import annotations

from pathlib import Path

import fitz
import saxonche
from facturx import get_facturx_xml_from_pdf, get_level, xml_check_xsd
from lxml import etree

from app.modules.facturx.schemas import (
    FacturXStages,
    FacturXValidationResult,
    StageResult,
    ValidationIssue,
)
from app.modules.facturx.translator import (
    translate_container_issue,
    translate_schematron_rule,
    translate_xsd_error,
)

MAX_PDF_BYTES = 10 * 1024 * 1024
MAX_XML_BYTES = 2 * 1024 * 1024

_SCHEMATRON_XSL_PATH = Path(__file__).resolve().parent / "assets" / "en16931_fr_ctc_v1.4.4.xsl"
_SVRL_NS = "http://purl.oclc.org/dsdl/svrl"

_PROFILE_LABELS: dict[str, str] = {
    "minimum": "MINIMUM",
    "basicwl": "BASIC WL",
    "basic": "BASIC",
    "en16931": "EN 16931",
    "extended": "EXTENDED",
}


class FacturXInputError(Exception):
    """Raised when the uploaded file is empty, oversized, corrupt, or unsupported."""

    def __init__(self, http_status: int, message: str) -> None:
        super().__init__(message)
        self.http_status = http_status
        self.message = message


def _detect_file_kind(data: bytes, filename: str | None) -> str:
    if not data:
        raise FacturXInputError(422, "Le fichier déposé est vide.")

    lower_name = (filename or "").lower().strip()
    is_pdf_magic = data.startswith(b"%PDF-")
    if lower_name.endswith(".pdf") or is_pdf_magic:
        if len(data) > MAX_PDF_BYTES:
            raise FacturXInputError(
                413,
                "Le fichier PDF dépasse la taille maximale autorisée (10 Mo).",
            )
        if not is_pdf_magic:
            raise FacturXInputError(
                422,
                "Le fichier PDF est corrompu ou invalide (en-tête %PDF- absent).",
            )
        return "pdf"

    stripped = data.lstrip(b"\xef\xbb\xbf \t\r\n")
    if lower_name.endswith(".xml") or stripped.startswith(b"<"):
        if len(data) > MAX_XML_BYTES:
            raise FacturXInputError(
                413,
                "Le fichier XML dépasse la taille maximale autorisée (2 Mo).",
            )
        return "xml"

    raise FacturXInputError(
        422,
        (
            "Format non pris en charge. Veuillez déposer un fichier Factur-X (.pdf) "
            "ou un fichier XML CII (.xml)."
        ),
    )


def _check_pdfa3_xmp(pdf_bytes: bytes) -> bool:
    """Return True if PDF XMP metadata declares PDF/A-3 or Factur-X/ZUGFeRD."""
    try:
        with fitz.open(stream=pdf_bytes, filetype="pdf") as doc:
            xmp = doc.get_xml_metadata() or ""
    except Exception:
        return False
    lowered = xmp.lower()
    return "pdfaid:part>3" in lowered or "factur-x" in lowered or "zugferd" in lowered


def _run_schematron(xml_bytes: bytes) -> list[ValidationIssue]:
    """Execute pinned XSLT 2.0 Schematron stylesheet in-process via saxonche."""
    xml_text = xml_bytes.decode("utf-8", errors="replace")
    with saxonche.PySaxonProcessor(license=False) as proc:
        xslt_proc = proc.new_xslt30_processor()
        executable = xslt_proc.compile_stylesheet(stylesheet_file=str(_SCHEMATRON_XSL_PATH))
        doc_node = proc.parse_xml(xml_text=xml_text)
        svrl_text = executable.transform_to_string(xdm_node=doc_node)

    if not svrl_text:
        return []

    svrl_root = etree.fromstring(svrl_text.encode("utf-8"))
    issues: list[ValidationIssue] = []
    for node in svrl_root.findall(f".//{{{_SVRL_NS}}}failed-assert"):
        rule_id = node.get("id") or "SCHEMATRON_RULE"
        flag = node.get("flag") or "fatal"
        issues.append(translate_schematron_rule(rule_id, flag=flag))

    for node in svrl_root.findall(f".//{{{_SVRL_NS}}}successful-report"):
        rule_id = node.get("id") or "SCHEMATRON_REPORT"
        flag = node.get("flag") or "warning"
        issues.append(translate_schematron_rule(rule_id, flag=flag))

    return issues


def validate_facturx_bytes(data: bytes, filename: str | None = None) -> FacturXValidationResult:
    """Run the 3-stage Factur-X validation pipeline (Container -> XSD -> Schematron)."""
    kind = _detect_file_kind(data, filename)
    errors: list[ValidationIssue] = []
    warnings: list[ValidationIssue] = []

    # Stage 1: Container & Attachment
    xml_bytes: bytes | None = None
    if kind == "pdf":
        try:
            _, xml_bytes = get_facturx_xml_from_pdf(data, check_xsd=False)
        except Exception:
            xml_bytes = None

        if not xml_bytes:
            errors.append(translate_container_issue("NO_EMBEDDED_XML"))
            return FacturXValidationResult(
                valid=False,
                profile_detected=None,
                stages=FacturXStages(
                    container=StageResult(
                        status="FAILED",
                        label_fr="Conteneur PDF/A-3 & XML",
                        detail_fr="Aucune pièce jointe XML Factur-X détectée dans le PDF.",
                    ),
                    xsd=StageResult(
                        status="SKIPPED",
                        label_fr="Schéma XSD CII",
                        detail_fr="Étape ignorée suite à l'échec de l'étape 1.",
                    ),
                    schematron=StageResult(
                        status="SKIPPED",
                        label_fr="Règles métier EN 16931 & BR-FR-CTC",
                        detail_fr="Étape ignorée suite à l'échec de l'étape 1.",
                    ),
                ),
                errors=errors,
                warnings=warnings,
            )

        if not _check_pdfa3_xmp(data):
            warnings.append(translate_container_issue("PDFA3_METADATA_MISSING", severity="WARNING"))

        container_stage = StageResult(
            status="PASSED",
            label_fr="Conteneur PDF/A-3 & XML",
            detail_fr="Pièce jointe factur-x.xml extraite avec succès.",
        )
    else:
        xml_bytes = data
        container_stage = StageResult(
            status="PASSED",
            label_fr="Conteneur PDF/A-3 & XML",
            detail_fr="Fichier XML CII autonome chargé.",
        )

    # Parse XML safely (no network, no external entities)
    parser = etree.XMLParser(resolve_entities=False, no_network=True)
    try:
        xml_root = etree.fromstring(xml_bytes, parser=parser)
    except etree.XMLSyntaxError as exc:
        if kind == "xml":
            raise FacturXInputError(422, "Le fichier XML est corrompu ou mal formé.") from exc
        errors.append(translate_xsd_error())
        return FacturXValidationResult(
            valid=False,
            profile_detected=None,
            stages=FacturXStages(
                container=container_stage,
                xsd=StageResult(
                    status="FAILED",
                    label_fr="Schéma XSD CII",
                    detail_fr="Le fichier XML extrait est syntaxiquement invalide.",
                ),
                schematron=StageResult(
                    status="SKIPPED",
                    label_fr="Règles métier EN 16931 & BR-FR-CTC",
                    detail_fr="Étape ignorée suite à l'échec de l'étape 2.",
                ),
            ),
            errors=errors,
            warnings=warnings,
        )

    try:
        raw_level = get_level(xml_root)
        profile_detected = _PROFILE_LABELS.get(str(raw_level).lower(), str(raw_level).upper())
    except Exception:
        profile_detected = None

    # Stage 2: Syntax (XSD)
    try:
        xml_check_xsd(xml_bytes, flavor="factur-x", level="en16931")
    except Exception:
        errors.append(translate_xsd_error())
        return FacturXValidationResult(
            valid=False,
            profile_detected=profile_detected,
            stages=FacturXStages(
                container=container_stage,
                xsd=StageResult(
                    status="FAILED",
                    label_fr="Schéma XSD CII",
                    detail_fr="Le XML ne respecte pas le schéma UN/CEFACT CII D16B.",
                ),
                schematron=StageResult(
                    status="SKIPPED",
                    label_fr="Règles métier EN 16931 & BR-FR-CTC",
                    detail_fr="Étape ignorée suite à l'échec de l'étape 2.",
                ),
            ),
            errors=errors,
            warnings=warnings,
        )

    xsd_stage = StageResult(
        status="PASSED",
        label_fr="Schéma XSD CII",
        detail_fr="Structure XML conforme au schéma UN/CEFACT CII D16B.",
    )

    # Stage 3: Business Rules (saxonche XSLT 2.0 Schematron)
    schematron_issues = _run_schematron(xml_bytes)
    for issue in schematron_issues:
        if issue.severity == "WARNING":
            warnings.append(issue)
        else:
            errors.append(issue)

    schematron_passed = len(errors) == 0
    schematron_stage = StageResult(
        status="PASSED" if schematron_passed else "FAILED",
        label_fr="Règles métier EN 16931 & BR-FR-CTC",
        detail_fr=(
            "Toutes les règles EN 16931 et BR-FR-CTC sont respectées."
            if schematron_passed
            else f"{len(errors)} règle(s) métier non respectée(s)."
        ),
    )

    return FacturXValidationResult(
        valid=schematron_passed,
        profile_detected=profile_detected,
        stages=FacturXStages(
            container=container_stage,
            xsd=xsd_stage,
            schematron=schematron_stage,
        ),
        errors=errors,
        warnings=warnings,
    )
