"""Offline unit tests for Module 3: PDF Auditor (SWE-AUD-001, SWE-AUD-002, SWE-WRK-002)."""

from __future__ import annotations

import io
import uuid
from unittest.mock import MagicMock

import fitz
import pytest
from PIL import Image

from app.modules.auditor.extractor import (
    RASTER_DPI,
    InvoiceExtraction,
    MockInvoiceExtractor,
    PdfValidationError,
    VertexGeminiExtractor,
    extract_pdf_pages,
    validate_pdf_bytes,
)
from app.modules.auditor.report import render_audit_report_pdf
from app.modules.auditor.rules import evaluate_invoice_compliance


def _make_digital_pdf(text: str, *, pages: int = 1) -> bytes:
    doc = fitz.open()
    for _ in range(pages):
        page = doc.new_page()
        page.insert_text((72, 72), text, fontsize=11)
    return doc.tobytes()


def _make_scanned_pdf() -> bytes:
    img = Image.new("RGB", (400, 300), color=(255, 255, 255))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    png_bytes = buf.getvalue()

    doc = fitz.open()
    page = doc.new_page()
    page.insert_image(fitz.Rect(50, 50, 350, 250), stream=png_bytes)
    return doc.tobytes()


def _make_sample_logo_png() -> bytes:
    img = Image.new("RGB", (120, 40), color=(30, 58, 138))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


@pytest.mark.swe("SWE-AUD-001")
def test_validate_pdf_bytes_accepts_valid_and_rejects_invalid() -> None:
    valid_pdf = _make_digital_pdf(
        "Facture N° FAC-2026-001 - Prestataire 732829320 - Client 552032534"
    )
    assert validate_pdf_bytes(valid_pdf, "facture.pdf") == 1

    with pytest.raises(PdfValidationError) as exc_ext:
        validate_pdf_bytes(valid_pdf, "facture.csv")
    assert exc_ext.value.http_status == 400

    with pytest.raises(PdfValidationError) as exc_magic:
        validate_pdf_bytes(b"NOT A PDF", "facture.pdf")
    assert exc_magic.value.http_status == 400

    with pytest.raises(PdfValidationError) as exc_size:
        validate_pdf_bytes(b"%PDF-1.4\n" + b"0" * 100, "facture.pdf", max_bytes=50)
    assert exc_size.value.http_status == 413

    too_many_pages = _make_digital_pdf("Page texte suffisamment long pour test.", pages=21)
    with pytest.raises(PdfValidationError) as exc_pages:
        validate_pdf_bytes(too_many_pages, "facture.pdf")
    assert exc_pages.value.http_status == 400


@pytest.mark.swe("SWE-AUD-001")
async def test_extract_pdf_pages_text_vs_raster_branching() -> None:
    digital_text = (
        "Facture N° FAC-2026-100\n"
        "Prestataire SIREN : 732829320\n"
        "Client SIREN : 552032534\n"
        "Prestation de services informatiques\n"
        "Total HT : 1000.00 Total TVA : 200.00 Total TTC : 1200.00\n"
    )
    digital_pdf = _make_digital_pdf(digital_text)
    digital_pages = extract_pdf_pages(digital_pdf)
    assert len(digital_pages) == 1
    assert digital_pages[0].mode == "text"
    assert digital_pages[0].image_png is None
    assert digital_pages[0].text is not None and len(digital_pages[0].text.strip()) >= 50

    scanned_pdf = _make_scanned_pdf()
    scanned_pages = extract_pdf_pages(scanned_pdf)
    assert len(scanned_pages) == 1
    assert scanned_pages[0].mode == "raster"
    assert scanned_pages[0].dpi == RASTER_DPI
    assert scanned_pages[0].image_png is not None
    assert scanned_pages[0].image_png.startswith(b"\x89PNG\r\n\x1a\n")

    extractor = MockInvoiceExtractor()
    extracted_digital = await extractor.extract(digital_pages)
    assert extracted_digital.seller_siren == "732829320"
    assert extracted_digital.buyer_siren == "552032534"
    assert extracted_digital.operation_nature == "prestation_services"

    extracted_scanned = await extractor.extract(scanned_pages)
    assert extracted_scanned.operation_nature == "prestation_services"


@pytest.mark.swe("SWE-AUD-001")
async def test_vertex_gemini_extractor_uses_schema_and_mocked_client() -> None:
    mock_response = MagicMock()
    mock_response.text = InvoiceExtraction(
        seller_name="ACME SAS",
        seller_siren="732829320",
        buyer_name="CLIENT SARL",
        buyer_siren="552032534",
        operation_nature="prestation_services",
    ).model_dump_json()

    mock_client = MagicMock()
    mock_client.models.generate_content.return_value = mock_response

    extractor = VertexGeminiExtractor(
        project_id="test-project",
        location="europe-west9",
        client=mock_client,
    )
    pages = extract_pdf_pages(_make_scanned_pdf())
    result = await extractor.extract(pages)
    assert result.seller_siren == "732829320"
    assert result.buyer_siren == "552032534"
    mock_client.models.generate_content.assert_called_once()


@pytest.mark.swe("SWE-AUD-002")
def test_cgi_2027_rules_and_tva_debits_never_red() -> None:
    # Service invoice missing buyer SIREN and missing TVA sur les debits
    extraction = InvoiceExtraction(
        seller_name="CABINET TEST SAS",
        seller_siren="732829320",
        buyer_name="CLIENT TEST",
        buyer_siren=None,
        billing_address="10 RUE DE PARIS, 75001 PARIS",
        operation_nature="prestation_services",
        tva_sur_debits_mention=False,
        invoice_number="FAC-001",
        issue_date="2026-12-01",
        due_date="2026-12-31",
        total_ht=100.0,
        total_tva=20.0,
        total_ttc=120.0,
        late_penalty_mention=True,
        recovery_40_eur_mention=True,
    )
    evaluation = evaluate_invoice_compliance(extraction)
    by_id = {r.rule_id: r for r in evaluation.rules}

    assert by_id["CGI_2027_BUYER_SIREN"].status == "RED"
    assert by_id["CGI_2027_DELIVERY_ADDRESS"].status == "GREEN"
    assert by_id["CGI_2027_OPERATION_NATURE"].status == "GREEN"
    assert by_id["CGI_2027_TVA_DEBITS"].status == "AMBER"
    assert by_id["CGI_2027_TVA_DEBITS"].status != "RED"
    assert "débits" in by_id["CGI_2027_TVA_DEBITS"].recommendation_fr.lower()


@pytest.mark.swe("SWE-AUD-002")
def test_cgi_2027_delivery_address_and_b2b_arithmetic() -> None:
    extraction = InvoiceExtraction(
        seller_name="VENDEUR SAS",
        seller_siren="732829320",
        buyer_name="ACHETEUR SARL",
        buyer_siren="552032534",
        billing_address="1 RUE A, 75001 PARIS",
        delivery_address=None,
        has_distinct_delivery_hint=True,
        operation_nature="livraison_biens",
        tva_sur_debits_mention=False,
        invoice_number="FAC-002",
        issue_date="2026-12-01",
        due_date="2026-12-31",
        total_ht=100.00,
        total_tva=20.00,
        total_ttc=125.00,  # Arithmetic mismatch
        late_penalty_mention=False,
        recovery_40_eur_mention=False,
    )
    evaluation = evaluate_invoice_compliance(extraction)
    by_id = {r.rule_id: r for r in evaluation.rules}

    assert by_id["CGI_2027_BUYER_SIREN"].status == "GREEN"
    assert by_id["CGI_2027_DELIVERY_ADDRESS"].status == "RED"
    assert by_id["CGI_2027_TVA_DEBITS"].status == "GREEN"
    assert by_id["B2B_AMOUNTS_ARITHMETIC"].status == "RED"
    assert by_id["B2B_LATE_PENALTIES"].status == "RED"
    assert by_id["B2B_RECOVERY_40_EUR"].status == "RED"


@pytest.mark.swe("SWE-WRK-002")
@pytest.mark.swe("SWE-NFR-001")
def test_weasyprint_report_standard_and_whitelabel() -> None:
    extraction = InvoiceExtraction(
        seller_name="CABINET TEST SAS",
        seller_siren="732829320",
        buyer_name="CLIENT TEST",
        buyer_siren="552032534",
        billing_address="10 RUE DE PARIS, 75001 PARIS",
        operation_nature="prestation_services",
        invoice_number="FAC-2026-009",
        issue_date="2026-12-10",
        due_date="2027-01-10",
        total_ht=500.0,
        total_tva=100.0,
        total_ttc=600.0,
        late_penalty_mention=True,
        recovery_40_eur_mention=True,
    )
    evaluation = evaluate_invoice_compliance(extraction)

    standard_pdf = render_audit_report_pdf(
        job_id=uuid.uuid4(),
        extraction=extraction,
        evaluation=evaluation,
    )
    assert standard_pdf.startswith(b"%PDF-")
    with fitz.open(stream=standard_pdf, filetype="pdf") as doc:
        text = "\n".join(doc.load_page(i).get_text("text") for i in range(doc.page_count))
    assert "CapFacture" in text
    assert "Plateforme Agréée" in text

    whitelabel_pdf = render_audit_report_pdf(
        job_id=uuid.uuid4(),
        extraction=extraction,
        evaluation=evaluation,
        cabinet_name="Cabinet Durand Expertise",
        logo_bytes=_make_sample_logo_png(),
    )
    assert whitelabel_pdf.startswith(b"%PDF-")
    with fitz.open(stream=whitelabel_pdf, filetype="pdf") as doc:
        wl_text = "\n".join(doc.load_page(i).get_text("text") for i in range(doc.page_count))
    assert "Cabinet Durand Expertise" in wl_text
