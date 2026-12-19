"""Offline unit & API tests for Module 4: Factur-X 1.10 (SWE-FTX-001, SWE-FTX-002)."""

from __future__ import annotations

import time
from collections.abc import AsyncGenerator
from typing import Any

import fitz
import httpx
import pytest
from facturx import get_facturx_xml_from_pdf
from lxml import etree

from app.db.models import Job
from app.db.session import get_db
from app.main import app
from app.modules.facturx.generator import build_cii_xml, generate_facturx_pdf
from app.modules.facturx.schemas import FacturXInvoiceRequest
from app.modules.facturx.validator import validate_facturx_bytes

_RAW_XPATH_MARKERS = ("/*:", "rsm:", "ram:", "//", "[@")


def _sample_invoice_payload() -> dict[str, Any]:
    return {
        "invoice_number": "FAC-2026-0042",
        "issue_date": "2026-12-19",
        "due_date": "2027-01-18",
        "currency": "EUR",
        "operation_nature": "prestation_services",
        "tva_sur_debits": False,
        "seller": {
            "name": "CapConseil Expertise SAS",
            "siren": "732829320",
            "address": {
                "line1": "24 rue de la Paix",
                "postal_code": "75002",
                "city": "Paris",
                "country_code": "FR",
            },
        },
        "buyer": {
            "name": "La Poste - Direction Achats",
            "siren": "356000000",
            "billing_address": {
                "line1": "9 rue du Colonel Pierre Avia",
                "postal_code": "75015",
                "city": "Paris",
                "country_code": "FR",
            },
        },
        "lines": [
            {
                "description": "Audit de préparation réforme facturation électronique",
                "quantity": 2,
                "unit_code": "DAY",
                "unit_price_ht": 850,
                "vat_rate": 20,
            }
        ],
    }


def _make_plain_pdf(text: str) -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), text, fontsize=11)
    return doc.tobytes()


class _FakeAsyncSession:
    def __init__(self) -> None:
        self.added: list[Any] = []
        self.committed = False

    def add(self, obj: Any) -> None:
        self.added.append(obj)

    async def commit(self) -> None:
        self.committed = True


@pytest.mark.swe("SWE-FTX-001")
def test_generate_facturx_pdf_and_roundtrip_validate() -> None:
    req = FacturXInvoiceRequest.model_validate(_sample_invoice_payload())
    started = time.perf_counter()
    pdf_bytes = generate_facturx_pdf(req)
    elapsed = time.perf_counter() - started

    assert elapsed <= 3.0
    assert pdf_bytes.startswith(b"%PDF-")

    filename, xml_bytes = get_facturx_xml_from_pdf(pdf_bytes, check_xsd=True)
    assert filename == "factur-x.xml"
    assert xml_bytes is not None

    result = validate_facturx_bytes(pdf_bytes, "facturx-specimen-FAC-2026-0042.pdf")
    assert result.valid is True
    assert result.profile_detected == "EN 16931"
    assert result.stages.container.status == "PASSED"
    assert result.stages.xsd.status == "PASSED"
    assert result.stages.schematron.status == "PASSED"
    assert result.errors == []
    assert result.warnings == []


@pytest.mark.swe("SWE-FTX-001")
def test_generate_facturx_with_delivery_address_zero_vat_and_debits() -> None:
    payload = _sample_invoice_payload()
    payload["operation_nature"] = "operations_mixtes"
    payload["tva_sur_debits"] = True
    payload["buyer"]["delivery_address"] = {
        "line1": "12 avenue Jean Jaurès",
        "postal_code": "69007",
        "city": "Lyon",
        "country_code": "FR",
    }
    payload["lines"].append(
        {
            "description": "Frais exonérés de TVA",
            "quantity": 1,
            "unit_code": "C62",
            "unit_price_ht": 100,
            "vat_rate": 0,
        }
    )

    req = FacturXInvoiceRequest.model_validate(payload)
    pdf_bytes = generate_facturx_pdf(req)
    result = validate_facturx_bytes(pdf_bytes, "specimen.pdf")
    assert result.valid is True
    assert result.stages.schematron.status == "PASSED"


@pytest.mark.swe("SWE-FTX-002")
def test_validate_plain_pdf_fails_stage1_no_embedded_xml() -> None:
    plain_pdf = _make_plain_pdf("Facture simple sans XML embarqué")
    result = validate_facturx_bytes(plain_pdf, "facture-simple.pdf")

    assert result.valid is False
    assert result.stages.container.status == "FAILED"
    assert result.stages.xsd.status == "SKIPPED"
    assert result.stages.schematron.status == "SKIPPED"
    assert len(result.errors) == 1
    assert result.errors[0].rule_id == "NO_EMBEDDED_XML"
    assert "XML Factur-X" in result.errors[0].message_fr


@pytest.mark.swe("SWE-FTX-002")
def test_validate_schematron_catches_br_fr_ctc_01_without_xpath() -> None:
    req = FacturXInvoiceRequest.model_validate(_sample_invoice_payload())
    xml_bytes = build_cii_xml(req)
    root = etree.fromstring(xml_bytes)

    ns = {
        "ram": "urn:un:unece:uncefact:data:standard:ReusableAggregateBusinessInformationEntity:100"
    }
    buyer_siren_el = root.find(".//ram:BuyerTradeParty/ram:SpecifiedLegalOrganization/ram:ID", ns)
    assert buyer_siren_el is not None
    buyer_siren_el.text = "INVALID"

    mutated_xml = etree.tostring(root, xml_declaration=True, encoding="UTF-8")
    result = validate_facturx_bytes(mutated_xml, "factur-x.xml")

    assert result.valid is False
    assert result.stages.xsd.status == "PASSED"
    assert result.stages.schematron.status == "FAILED"
    rule_ids = [err.rule_id for err in result.errors]
    assert "BR-FR-CTC-01" in rule_ids
    for err in result.errors:
        for marker in _RAW_XPATH_MARKERS:
            assert marker not in err.message_fr
            assert marker not in err.remediation_fr


@pytest.mark.swe("SWE-FTX-002")
def test_validate_schematron_catches_broken_total_br_co_15() -> None:
    req = FacturXInvoiceRequest.model_validate(_sample_invoice_payload())
    xml_bytes = build_cii_xml(req)
    root = etree.fromstring(xml_bytes)

    ns = {
        "ram": "urn:un:unece:uncefact:data:standard:ReusableAggregateBusinessInformationEntity:100"
    }
    grand_total_el = root.find(
        ".//ram:SpecifiedTradeSettlementHeaderMonetarySummation/ram:GrandTotalAmount", ns
    )
    assert grand_total_el is not None
    grand_total_el.text = "9999.99"

    mutated_xml = etree.tostring(root, xml_declaration=True, encoding="UTF-8")
    result = validate_facturx_bytes(mutated_xml, "factur-x.xml")

    assert result.valid is False
    assert result.stages.schematron.status == "FAILED"
    assert any(err.rule_id == "BR-CO-15" for err in result.errors)
    for err in result.errors:
        for marker in _RAW_XPATH_MARKERS:
            assert marker not in err.message_fr


@pytest.mark.swe("SWE-FTX-001")
async def test_api_generate_facturx_success_and_validation_error() -> None:
    fake_db = _FakeAsyncSession()

    async def _override_db() -> AsyncGenerator[_FakeAsyncSession, None]:
        yield fake_db

    app.dependency_overrides[get_db] = _override_db
    try:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            ok_resp = await client.post("/api/v1/facturx/generate", json=_sample_invoice_payload())
            assert ok_resp.status_code == 200
            assert ok_resp.headers["content-type"] == "application/pdf"
            assert "facturx-specimen-FAC-2026-0042.pdf" in ok_resp.headers["content-disposition"]
            assert ok_resp.content.startswith(b"%PDF-")
            assert "anon_session_token" in ok_resp.cookies
            assert fake_db.committed is True
            assert len(fake_db.added) == 1
            assert isinstance(fake_db.added[0], Job)
            assert fake_db.added[0].job_type == "FACTURX_GEN"

            bad_payload = _sample_invoice_payload()
            bad_payload["buyer"]["siren"] = "123456789"
            bad_resp = await client.post("/api/v1/facturx/generate", json=bad_payload)
            assert bad_resp.status_code == 422
            body = bad_resp.json()
            assert "Données de facture invalides" in body["detail"]
            assert any(err["field"] == "buyer.siren" for err in body["field_errors"])
    finally:
        app.dependency_overrides.clear()


@pytest.mark.swe("SWE-FTX-002")
async def test_api_validate_facturx_endpoints() -> None:
    fake_db = _FakeAsyncSession()

    async def _override_db() -> AsyncGenerator[_FakeAsyncSession, None]:
        yield fake_db

    app.dependency_overrides[get_db] = _override_db
    try:
        req = FacturXInvoiceRequest.model_validate(_sample_invoice_payload())
        valid_pdf = generate_facturx_pdf(req)
        plain_pdf = _make_plain_pdf("Facture simple")

        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            ok_resp = await client.post(
                "/api/v1/facturx/validate",
                files={"file": ("specimen.pdf", valid_pdf, "application/pdf")},
            )
            assert ok_resp.status_code == 200
            assert ok_resp.json()["valid"] is True
            assert len(fake_db.added) == 1
            assert fake_db.added[0].job_type == "FACTURX_VAL"

            plain_resp = await client.post(
                "/api/v1/facturx/validate",
                files={"file": ("plain.pdf", plain_pdf, "application/pdf")},
            )
            assert plain_resp.status_code == 200
            plain_data = plain_resp.json()
            assert plain_data["valid"] is False
            assert plain_data["errors"][0]["rule_id"] == "NO_EMBEDDED_XML"

            txt_resp = await client.post(
                "/api/v1/facturx/validate",
                files={"file": ("notes.txt", b"hello", "text/plain")},
            )
            assert txt_resp.status_code == 422
            assert "Format non pris en charge" in txt_resp.json()["detail"]
    finally:
        app.dependency_overrides.clear()


@pytest.mark.swe("SWE-FTX-002")
def test_validate_rejects_xxe_doctype_and_entity_xml() -> None:
    """XML containing <!DOCTYPE or <!ENTITY is rejected up front with XML_DOCTYPE_FORBIDDEN."""
    xxe_xml = (
        b'<?xml version="1.0" encoding="UTF-8"?>\n'
        b'<!DOCTYPE foo [<!ENTITY xxe SYSTEM "file:///etc/passwd">]>\n'
        b"<rsm:CrossIndustryInvoice "
        b'xmlns:rsm="urn:un:unece:uncefact:data:standard:CrossIndustryInvoice:100">'
        b"</rsm:CrossIndustryInvoice>"
    )
    result = validate_facturx_bytes(xxe_xml, "xxe.xml")
    assert result.valid is False
    assert result.stages.xsd.status == "FAILED"
    assert result.stages.schematron.status == "SKIPPED"
    assert any(err.rule_id == "XML_DOCTYPE_FORBIDDEN" for err in result.errors)


@pytest.mark.swe("SWE-FTX-002")
def test_validate_profile_aware_xsd_minimum_xml() -> None:
    """MINIMUM profile CII XML validates against its own XSD without false EN 16931 failure."""
    minimum_xml = b"""<?xml version="1.0" encoding="UTF-8"?>
<rsm:CrossIndustryInvoice
    xmlns:rsm="urn:un:unece:uncefact:data:standard:CrossIndustryInvoice:100"
    xmlns:ram="urn:un:unece:uncefact:data:standard:ReusableAggregateBusinessInformationEntity:100"
    xmlns:udt="urn:un:unece:uncefact:data:standard:UnqualifiedDataType:100">
  <rsm:ExchangedDocumentContext>
    <ram:GuidelineSpecifiedDocumentContextParameter>
      <ram:ID>urn:factur-x.eu:1p0:minimum</ram:ID>
    </ram:GuidelineSpecifiedDocumentContextParameter>
  </rsm:ExchangedDocumentContext>
  <rsm:ExchangedDocument>
    <ram:ID>MIN-2026-001</ram:ID>
    <ram:TypeCode>380</ram:TypeCode>
    <ram:IssueDateTime>
      <udt:DateTimeString format="102">20261219</udt:DateTimeString>
    </ram:IssueDateTime>
  </rsm:ExchangedDocument>
  <rsm:SupplyChainTradeTransaction>
    <ram:ApplicableHeaderTradeAgreement>
      <ram:SellerTradeParty>
        <ram:Name>CapConseil</ram:Name>
        <ram:PostalTradeAddress>
          <ram:CountryID>FR</ram:CountryID>
        </ram:PostalTradeAddress>
      </ram:SellerTradeParty>
      <ram:BuyerTradeParty>
        <ram:Name>Client Test</ram:Name>
      </ram:BuyerTradeParty>
    </ram:ApplicableHeaderTradeAgreement>
    <ram:ApplicableHeaderTradeDelivery/>
    <ram:ApplicableHeaderTradeSettlement>
      <ram:InvoiceCurrencyCode>EUR</ram:InvoiceCurrencyCode>
      <ram:SpecifiedTradeSettlementHeaderMonetarySummation>
        <ram:TaxBasisTotalAmount>100.00</ram:TaxBasisTotalAmount>
        <ram:TaxTotalAmount currencyID="EUR">20.00</ram:TaxTotalAmount>
        <ram:GrandTotalAmount>120.00</ram:GrandTotalAmount>
        <ram:DuePayableAmount>120.00</ram:DuePayableAmount>
      </ram:SpecifiedTradeSettlementHeaderMonetarySummation>
    </ram:ApplicableHeaderTradeSettlement>
  </rsm:SupplyChainTradeTransaction>
</rsm:CrossIndustryInvoice>"""
    result = validate_facturx_bytes(minimum_xml, "minimum.xml")
    assert result.profile_detected == "MINIMUM"
    assert result.stages.xsd.status == "PASSED"


@pytest.mark.swe("SWE-FTX-002")
def test_validate_rejects_pdf_without_pdfa3_xmp_metadata() -> None:
    """A plain PDF with embedded factur-x.xml but no PDF/A-3 XMP fails Stage 1."""
    req = FacturXInvoiceRequest.model_validate(_sample_invoice_payload())
    xml_bytes = build_cii_xml(req)

    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), "PDF non PDF/A-3", fontsize=11)
    doc.embfile_add("factur-x.xml", xml_bytes)
    non_pdfa3_bytes = doc.tobytes()

    result = validate_facturx_bytes(non_pdfa3_bytes, "non-pdfa3.pdf")
    assert result.valid is False
    assert result.stages.container.status == "FAILED"
    assert result.stages.xsd.status == "SKIPPED"
    assert result.stages.schematron.status == "SKIPPED"
    assert any(err.rule_id == "MISSING_PDFA3_METADATA" for err in result.errors)


@pytest.mark.swe("SWE-FTX-002")
def test_validate_reuses_cached_saxon_executable_threadsafe() -> None:
    """Concurrent validations reuse the single cached Saxon processor and executable."""
    from concurrent.futures import ThreadPoolExecutor

    import app.modules.facturx.validator as fx_val

    req = FacturXInvoiceRequest.model_validate(_sample_invoice_payload())
    xml_bytes = build_cii_xml(req)

    # Warm up cache
    first = validate_facturx_bytes(xml_bytes, "warmup.xml")
    assert first.valid is True
    cached_proc = fx_val._SAXON_PROCESSOR
    cached_exe = fx_val._SAXON_EXECUTABLE
    assert cached_proc is not None and cached_exe is not None

    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(lambda _: validate_facturx_bytes(xml_bytes, "c.xml"), range(6)))

    assert all(r.valid is True for r in results)
    assert fx_val._SAXON_PROCESSOR is cached_proc
    assert fx_val._SAXON_EXECUTABLE is cached_exe
