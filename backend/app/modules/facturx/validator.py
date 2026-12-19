"""3-stage Factur-X 1.10 validator: Container -> XSD -> Schematron (SWE-FTX-002)."""

from __future__ import annotations

import io
import re
import threading
from pathlib import Path

import fitz
import saxonche
from facturx import get_level, xml_check_xsd
from lxml import etree
from pypdf import PdfReader

from app.modules.facturx.schemas import (
    FacturXStages,
    FacturXValidationResult,
    StageResult,
    ValidationIssue,
)
from app.modules.facturx.translator import (
    translate_container_issue,
    translate_doctype_forbidden,
    translate_schematron_rule,
    translate_xsd_error,
)

MAX_PDF_BYTES = 10 * 1024 * 1024
MAX_XML_BYTES = 2 * 1024 * 1024

_SCHEMATRON_XSL_PATH = Path(__file__).resolve().parent / "assets" / "en16931_fr_ctc_v1.4.4.xsl"
_SVRL_NS = "http://purl.oclc.org/dsdl/svrl"
_NS_PDFAID = "http://www.aiim.org/pdfa/ns/id/"
_FX_XMP_NAMESPACES = (
    "urn:factur-x:pdfa:CrossIndustryDocument:invoice:1p0#",
    "urn:ferd:pdfa:CrossIndustryDocument:invoice:2p0#",
    "urn:zugferd:pdfa:CrossIndustryDocument:invoice:2p0#",
)
_TARGET_XML_FILENAMES = frozenset({"factur-x.xml", "zugferd-invoice.xml", "xrechnung.xml"})
_FORBIDDEN_XML_DECL_RE = re.compile(rb"<!\s*(?:DOCTYPE|ENTITY)\b", re.IGNORECASE)
_FORBIDDEN_XML_DECL_TEXT_RE = re.compile(r"<!\s*(?:DOCTYPE|ENTITY)\b", re.IGNORECASE)
_SUPPORTED_XSD_LEVELS = frozenset(
    {"minimum", "basicwl", "basic", "en16931", "extended", "extended-ctc-fr"}
)

_SAXON_LOCK = threading.Lock()
_SAXON_PROCESSOR: saxonche.PySaxonProcessor | None = None
_SAXON_EXECUTABLE: saxonche.PyXsltExecutable | None = None

_PROFILE_LABELS: dict[str, str] = {
    "minimum": "MINIMUM",
    "basicwl": "BASIC WL",
    "basic": "BASIC",
    "en16931": "EN 16931",
    "extended": "EXTENDED",
    "extended-ctc-fr": "EXTENDED-CTC-FR",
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


def _make_safe_xml_parser() -> etree.XMLParser:
    """Create a hardened lxml parser blocking entities, DTDs, and network access."""
    return etree.XMLParser(resolve_entities=False, no_network=True, dtd_validation=False)


def _contains_forbidden_xml_declarations(xml_bytes: bytes) -> bool:
    """Return True if raw XML bytes contain <!DOCTYPE or <!ENTITY (XXE/SSRF guard)."""
    if _FORBIDDEN_XML_DECL_RE.search(xml_bytes):
        return True
    if xml_bytes.startswith((b"\xff\xfe", b"\xfe\xff")):
        decoded = xml_bytes.decode("utf-16", errors="ignore")
        return bool(_FORBIDDEN_XML_DECL_TEXT_RE.search(decoded))
    return False


def _extract_facturx_xml_from_pdf_safely(pdf_bytes: bytes) -> bytes | None:
    """Extract raw embedded Factur-X XML bytes from PDF without parsing XML."""
    try:
        with fitz.open(stream=pdf_bytes, filetype="pdf") as doc:
            for name in doc.embfile_names():
                if name.lower().strip() in _TARGET_XML_FILENAMES:
                    content = doc.embfile_get(name)
                    if content:
                        return bytes(content)
    except Exception:
        pass

    try:
        reader = PdfReader(io.BytesIO(pdf_bytes))
        for attach in reader.attachment_list:
            if attach.name.lower().strip() in _TARGET_XML_FILENAMES and attach.content:
                return bytes(attach.content)
    except Exception:
        return None
    return None


def _check_pdfa3_xmp(pdf_bytes: bytes) -> bool:
    """Return True iff PDF XMP declares pdfaid:part=3, pdfaid:conformance A/B/U, and Factur-X."""
    try:
        with fitz.open(stream=pdf_bytes, filetype="pdf") as doc:
            xmp = doc.get_xml_metadata() or ""
    except Exception:
        return False

    if not xmp.strip():
        return False

    xmp_bytes = xmp.encode("utf-8", errors="ignore")
    if _contains_forbidden_xml_declarations(xmp_bytes):
        return False

    try:
        xmp_root = etree.fromstring(xmp_bytes, parser=_make_safe_xml_parser())
    except etree.XMLSyntaxError:
        return False

    has_part_3 = False
    has_valid_conformance = False
    has_facturx_xmp = False

    part_tag = f"{{{_NS_PDFAID}}}part"
    conf_tag = f"{{{_NS_PDFAID}}}conformance"

    for elem in xmp_root.iter():
        if elem.tag == part_tag and (elem.text or "").strip() == "3":
            has_part_3 = True
        if elem.tag == conf_tag and (elem.text or "").strip().upper() in {"A", "B", "U"}:
            has_valid_conformance = True

        attr_part = elem.attrib.get(part_tag)
        if attr_part is not None and attr_part.strip() == "3":
            has_part_3 = True
        attr_conf = elem.attrib.get(conf_tag)
        if attr_conf is not None and attr_conf.strip().upper() in {"A", "B", "U"}:
            has_valid_conformance = True

        if (
            isinstance(elem.tag, str)
            and any(elem.tag.startswith(f"{{{ns}}}") for ns in _FX_XMP_NAMESPACES)
        ) or (elem.text or "").strip() in _FX_XMP_NAMESPACES:
            has_facturx_xmp = True

    return has_part_3 and has_valid_conformance and has_facturx_xmp


def _get_schematron_runtime() -> tuple[saxonche.PySaxonProcessor, saxonche.PyXsltExecutable]:
    """Lazily initialize and cache the Saxon processor and compiled XSLT 3.0 executable."""
    global _SAXON_PROCESSOR, _SAXON_EXECUTABLE
    if _SAXON_PROCESSOR is None or _SAXON_EXECUTABLE is None:
        proc = saxonche.PySaxonProcessor(license=False)
        xslt_proc = proc.new_xslt30_processor()
        executable = xslt_proc.compile_stylesheet(stylesheet_file=str(_SCHEMATRON_XSL_PATH))
        _SAXON_PROCESSOR = proc
        _SAXON_EXECUTABLE = executable
    return _SAXON_PROCESSOR, _SAXON_EXECUTABLE


def _run_schematron(xml_bytes: bytes) -> list[ValidationIssue]:
    """Execute pinned XSLT 2.0 Schematron stylesheet via thread-safe cached saxonche."""
    xml_text = xml_bytes.decode("utf-8", errors="replace")
    with _SAXON_LOCK:
        proc, executable = _get_schematron_runtime()
        doc_node = proc.parse_xml(xml_text=xml_text)
        svrl_text = executable.transform_to_string(xdm_node=doc_node)

    if not svrl_text:
        return []

    svrl_root = etree.fromstring(svrl_text.encode("utf-8"), parser=_make_safe_xml_parser())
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
        xml_bytes = _extract_facturx_xml_from_pdf_safely(data)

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
            errors.append(translate_container_issue("MISSING_PDFA3_METADATA"))
            return FacturXValidationResult(
                valid=False,
                profile_detected=None,
                stages=FacturXStages(
                    container=StageResult(
                        status="FAILED",
                        label_fr="Conteneur PDF/A-3 & XML",
                        detail_fr=(
                            "Le conteneur PDF ne comporte pas les métadonnées XMP PDF/A-3 "
                            "Factur-X requises."
                        ),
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

        container_stage = StageResult(
            status="PASSED",
            label_fr="Conteneur PDF/A-3 & XML",
            detail_fr="Conteneur PDF/A-3 et pièce jointe factur-x.xml vérifiés avec succès.",
        )
    else:
        xml_bytes = data
        container_stage = StageResult(
            status="PASSED",
            label_fr="Conteneur PDF/A-3 & XML",
            detail_fr="Fichier XML CII autonome chargé.",
        )

    # Block XXE / SSRF (<!DOCTYPE or <!ENTITY) BEFORE passing XML to lxml or saxonche
    if _contains_forbidden_xml_declarations(xml_bytes):
        errors.append(translate_doctype_forbidden())
        return FacturXValidationResult(
            valid=False,
            profile_detected=None,
            stages=FacturXStages(
                container=container_stage,
                xsd=StageResult(
                    status="FAILED",
                    label_fr="Schéma XSD CII",
                    detail_fr="Déclaration XML interdite (DOCTYPE ou ENTITY) détectée.",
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

    # Parse XML safely (no network, no external entities, no DTD)
    try:
        xml_root = etree.fromstring(xml_bytes, parser=_make_safe_xml_parser())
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

    detected_level: str | None = None
    try:
        raw_level = str(get_level(xml_root, flavor="factur-x")).lower().strip()
        if raw_level in _SUPPORTED_XSD_LEVELS:
            detected_level = raw_level
        profile_detected = _PROFILE_LABELS.get(raw_level, raw_level.upper())
    except Exception:
        profile_detected = None

    # Stage 2: Profile-aware Syntax (XSD)
    try:
        xml_check_xsd(xml_root, flavor="factur-x", level=detected_level or "en16931")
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
        detail_fr=(
            f"Structure XML conforme au schéma UN/CEFACT CII D16B (profil {profile_detected})."
            if profile_detected
            else "Structure XML conforme au schéma UN/CEFACT CII D16B."
        ),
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
