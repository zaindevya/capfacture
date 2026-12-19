"""Factur-X 1.10 (EN 16931) CII XML & PDF/A-3 generator (SWE-FTX-001)."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

from facturx import generate_from_binary
from jinja2 import Environment, FileSystemLoader, select_autoescape
from lxml import etree
from weasyprint import HTML

from app.modules.facturx.schemas import FacturXInvoiceRequest

_TEMPLATES_DIR = Path(__file__).resolve().parent / "templates"
_JINJA_ENV = Environment(
    loader=FileSystemLoader(str(_TEMPLATES_DIR)),
    autoescape=select_autoescape(["html", "xml"]),
)

_NS_RSM = "urn:un:unece:uncefact:data:standard:CrossIndustryInvoice:100"
_NS_RAM = "urn:un:unece:uncefact:data:standard:ReusableAggregateBusinessInformationEntity:100"
_NS_UDT = "urn:un:unece:uncefact:data:standard:UnqualifiedDataType:100"
_NS_QDT = "urn:un:unece:uncefact:data:standard:QualifiedDataType:100"

_NSMAP = {
    "rsm": _NS_RSM,
    "ram": _NS_RAM,
    "udt": _NS_UDT,
    "qdt": _NS_QDT,
}

_OPERATION_NATURE_LABELS: dict[str, str] = {
    "livraison_biens": "Livraison de biens",
    "prestation_services": "Prestation de services",
    "operations_mixtes": "Opérations mixtes (biens et services)",
}

_UNIT_LABELS: dict[str, str] = {
    "C62": "Unité",
    "HUR": "Heure",
    "DAY": "Jour",
}

_TWO_PLACES = Decimal("0.01")


def _q2(val: Decimal) -> Decimal:
    return val.quantize(_TWO_PLACES, rounding=ROUND_HALF_UP)


def _fmt2(val: Decimal) -> str:
    return f"{_q2(val):.2f}"


def _rsm(tag: str) -> str:
    return f"{{{_NS_RSM}}}{tag}"


def _ram(tag: str) -> str:
    return f"{{{_NS_RAM}}}{tag}"


def _udt(tag: str) -> str:
    return f"{{{_NS_UDT}}}{tag}"


@dataclass(frozen=True)
class _ComputedTotals:
    line_totals: list[Decimal]
    tax_basis_total: Decimal
    vat_breakdown: list[tuple[Decimal, Decimal, Decimal]]
    tax_total: Decimal
    grand_total: Decimal


def _compute_totals(req: FacturXInvoiceRequest) -> _ComputedTotals:
    line_totals: list[Decimal] = []
    basis_by_rate: dict[Decimal, Decimal] = defaultdict(lambda: Decimal("0.00"))

    for line in req.lines:
        line_net = _q2(line.quantity * line.unit_price_ht)
        line_totals.append(line_net)
        basis_by_rate[line.vat_rate] += line_net

    tax_basis_total = sum(line_totals, Decimal("0.00"))
    vat_breakdown: list[tuple[Decimal, Decimal, Decimal]] = []
    tax_total = Decimal("0.00")

    for rate in sorted(basis_by_rate.keys()):
        basis = _q2(basis_by_rate[rate])
        tax_amt = _q2(basis * rate / Decimal("100"))
        vat_breakdown.append((rate, basis, tax_amt))
        tax_total += tax_amt

    tax_total = _q2(tax_total)
    grand_total = _q2(tax_basis_total + tax_total)
    return _ComputedTotals(
        line_totals=line_totals,
        tax_basis_total=tax_basis_total,
        vat_breakdown=vat_breakdown,
        tax_total=tax_total,
        grand_total=grand_total,
    )


def _add_trade_party(
    parent: etree._Element,
    tag: str,
    *,
    name: str,
    siren: str,
    line1: str,
    postal_code: str,
    city: str,
    country_code: str,
    tva_intra: str | None = None,
) -> None:
    party = etree.SubElement(parent, _ram(tag))
    etree.SubElement(party, _ram("Name")).text = name

    legal_org = etree.SubElement(party, _ram("SpecifiedLegalOrganization"))
    legal_id = etree.SubElement(legal_org, _ram("ID"), schemeID="0002")
    legal_id.text = siren

    postal = etree.SubElement(party, _ram("PostalTradeAddress"))
    etree.SubElement(postal, _ram("PostcodeCode")).text = postal_code
    etree.SubElement(postal, _ram("LineOne")).text = line1
    etree.SubElement(postal, _ram("CityName")).text = city
    etree.SubElement(postal, _ram("CountryID")).text = country_code

    if tva_intra:
        tax_reg = etree.SubElement(party, _ram("SpecifiedTaxRegistration"))
        tax_id = etree.SubElement(tax_reg, _ram("ID"), schemeID="VA")
        tax_id.text = tva_intra


def build_cii_xml(req: FacturXInvoiceRequest) -> bytes:
    """Build a UN/CEFACT CII D16B XML document conforming to Factur-X EN 16931."""
    totals = _compute_totals(req)

    root = etree.Element(_rsm("CrossIndustryInvoice"), nsmap=_NSMAP)

    # 1. ExchangedDocumentContext
    ctx = etree.SubElement(root, _rsm("ExchangedDocumentContext"))
    guideline = etree.SubElement(ctx, _ram("GuidelineSpecifiedDocumentContextParameter"))
    etree.SubElement(guideline, _ram("ID")).text = "urn:cen.eu:en16931:2017"

    # 2. ExchangedDocument
    doc = etree.SubElement(root, _rsm("ExchangedDocument"))
    etree.SubElement(doc, _ram("ID")).text = req.invoice_number
    etree.SubElement(doc, _ram("TypeCode")).text = "380"
    issue_dt = etree.SubElement(doc, _ram("IssueDateTime"))
    etree.SubElement(issue_dt, _udt("DateTimeString"), format="102").text = req.issue_date.strftime(
        "%Y%m%d"
    )

    pmt_note = etree.SubElement(doc, _ram("IncludedNote"))
    etree.SubElement(
        pmt_note, _ram("Content")
    ).text = f"{req.payment_terms} {req.late_penalty_mention} {req.recovery_40_eur_mention}"
    etree.SubElement(pmt_note, _ram("SubjectCode")).text = "PMT"

    aab_note = etree.SubElement(doc, _ram("IncludedNote"))
    etree.SubElement(
        aab_note, _ram("Content")
    ).text = f"Nature de l'opération : {_OPERATION_NATURE_LABELS[req.operation_nature]}"
    etree.SubElement(aab_note, _ram("SubjectCode")).text = "AAB"

    if req.tva_sur_debits:
        reg_note = etree.SubElement(doc, _ram("IncludedNote"))
        etree.SubElement(
            reg_note, _ram("Content")
        ).text = "Option pour le paiement de la TVA d'après les débits"
        etree.SubElement(reg_note, _ram("SubjectCode")).text = "REG"

    # 3. SupplyChainTradeTransaction
    tx = etree.SubElement(root, _rsm("SupplyChainTradeTransaction"))

    for idx, (line, line_net) in enumerate(
        zip(req.lines, totals.line_totals, strict=True), start=1
    ):
        line_el = etree.SubElement(tx, _ram("IncludedSupplyChainTradeLineItem"))
        assoc = etree.SubElement(line_el, _ram("AssociatedDocumentLineDocument"))
        etree.SubElement(assoc, _ram("LineID")).text = str(idx)

        prod = etree.SubElement(line_el, _ram("SpecifiedTradeProduct"))
        etree.SubElement(prod, _ram("Name")).text = line.description

        line_agr = etree.SubElement(line_el, _ram("SpecifiedLineTradeAgreement"))
        net_price = etree.SubElement(line_agr, _ram("NetPriceProductTradePrice"))
        etree.SubElement(net_price, _ram("ChargeAmount")).text = _fmt2(line.unit_price_ht)

        line_del = etree.SubElement(line_el, _ram("SpecifiedLineTradeDelivery"))
        etree.SubElement(line_del, _ram("BilledQuantity"), unitCode=line.unit_code).text = str(
            line.quantity
        )

        line_settle = etree.SubElement(line_el, _ram("SpecifiedLineTradeSettlement"))
        line_tax = etree.SubElement(line_settle, _ram("ApplicableTradeTax"))
        etree.SubElement(line_tax, _ram("TypeCode")).text = "VAT"
        etree.SubElement(line_tax, _ram("CategoryCode")).text = (
            "E" if line.vat_rate == Decimal("0") else "S"
        )
        etree.SubElement(line_tax, _ram("RateApplicablePercent")).text = f"{line.vat_rate:.2f}"

        line_sum = etree.SubElement(
            line_settle, _ram("SpecifiedTradeSettlementLineMonetarySummation")
        )
        etree.SubElement(line_sum, _ram("LineTotalAmount")).text = _fmt2(line_net)

    # Header Trade Agreement
    agreement = etree.SubElement(tx, _ram("ApplicableHeaderTradeAgreement"))
    _add_trade_party(
        agreement,
        "SellerTradeParty",
        name=req.seller.name,
        siren=req.seller.siren,
        line1=req.seller.address.line1,
        postal_code=req.seller.address.postal_code,
        city=req.seller.address.city,
        country_code=req.seller.address.country_code,
        tva_intra=req.seller.tva_intra,
    )
    _add_trade_party(
        agreement,
        "BuyerTradeParty",
        name=req.buyer.name,
        siren=req.buyer.siren,
        line1=req.buyer.billing_address.line1,
        postal_code=req.buyer.billing_address.postal_code,
        city=req.buyer.billing_address.city,
        country_code=req.buyer.billing_address.country_code,
    )

    # Header Trade Delivery (required by CII D16B sequence even when empty)
    delivery = etree.SubElement(tx, _ram("ApplicableHeaderTradeDelivery"))
    if req.buyer.delivery_address is not None:
        ship_to = etree.SubElement(delivery, _ram("ShipToTradeParty"))
        etree.SubElement(ship_to, _ram("Name")).text = req.buyer.name
        ship_addr = etree.SubElement(ship_to, _ram("PostalTradeAddress"))
        etree.SubElement(
            ship_addr, _ram("PostcodeCode")
        ).text = req.buyer.delivery_address.postal_code
        etree.SubElement(ship_addr, _ram("LineOne")).text = req.buyer.delivery_address.line1
        etree.SubElement(ship_addr, _ram("CityName")).text = req.buyer.delivery_address.city
        etree.SubElement(
            ship_addr, _ram("CountryID")
        ).text = req.buyer.delivery_address.country_code

    # Header Trade Settlement
    settlement = etree.SubElement(tx, _ram("ApplicableHeaderTradeSettlement"))
    etree.SubElement(settlement, _ram("InvoiceCurrencyCode")).text = req.currency

    for rate, basis, tax_amt in totals.vat_breakdown:
        tax_el = etree.SubElement(settlement, _ram("ApplicableTradeTax"))
        etree.SubElement(tax_el, _ram("CalculatedAmount")).text = _fmt2(tax_amt)
        etree.SubElement(tax_el, _ram("TypeCode")).text = "VAT"
        if rate == Decimal("0"):
            etree.SubElement(tax_el, _ram("ExemptionReason")).text = "Exonération de TVA"
        etree.SubElement(tax_el, _ram("BasisAmount")).text = _fmt2(basis)
        etree.SubElement(tax_el, _ram("CategoryCode")).text = "E" if rate == Decimal("0") else "S"
        etree.SubElement(tax_el, _ram("RateApplicablePercent")).text = f"{rate:.2f}"

    terms = etree.SubElement(settlement, _ram("SpecifiedTradePaymentTerms"))
    etree.SubElement(terms, _ram("Description")).text = req.payment_terms
    due_dt = etree.SubElement(terms, _ram("DueDateDateTime"))
    etree.SubElement(due_dt, _udt("DateTimeString"), format="102").text = req.due_date.strftime(
        "%Y%m%d"
    )

    summation = etree.SubElement(
        settlement, _ram("SpecifiedTradeSettlementHeaderMonetarySummation")
    )
    etree.SubElement(summation, _ram("LineTotalAmount")).text = _fmt2(totals.tax_basis_total)
    etree.SubElement(summation, _ram("TaxBasisTotalAmount")).text = _fmt2(totals.tax_basis_total)
    tax_total_el = etree.SubElement(summation, _ram("TaxTotalAmount"), currencyID=req.currency)
    tax_total_el.text = _fmt2(totals.tax_total)
    etree.SubElement(summation, _ram("GrandTotalAmount")).text = _fmt2(totals.grand_total)
    etree.SubElement(summation, _ram("DuePayableAmount")).text = _fmt2(totals.grand_total)

    return etree.tostring(root, xml_declaration=True, encoding="UTF-8", pretty_print=True)


def generate_facturx_pdf(req: FacturXInvoiceRequest) -> bytes:
    """Render visual French PDF and embed UN/CEFACT CII XML as Factur-X 1.10 PDF/A-3."""
    totals = _compute_totals(req)
    template = _JINJA_ENV.get_template("facturx_invoice.html")

    computed_lines = [
        {
            "description": line.description,
            "quantity": str(line.quantity),
            "unit_label": _UNIT_LABELS.get(line.unit_code, line.unit_code),
            "unit_price_ht": _fmt2(line.unit_price_ht),
            "vat_rate": f"{line.vat_rate:.1f}".rstrip("0").rstrip("."),
            "line_total_ht": _fmt2(line_net),
        }
        for line, line_net in zip(req.lines, totals.line_totals, strict=True)
    ]

    vat_breakdown_ctx = [
        {
            "rate": f"{rate:.1f}".rstrip("0").rstrip("."),
            "basis": _fmt2(basis),
            "amount": _fmt2(tax_amt),
        }
        for rate, basis, tax_amt in totals.vat_breakdown
    ]

    html_content = template.render(
        invoice=req,
        issue_date_fr=req.issue_date.strftime("%d/%m/%Y"),
        due_date_fr=req.due_date.strftime("%d/%m/%Y"),
        operation_nature_fr=_OPERATION_NATURE_LABELS[req.operation_nature],
        computed_lines=computed_lines,
        vat_breakdown=vat_breakdown_ctx,
        total_ht=_fmt2(totals.tax_basis_total),
        total_tva=_fmt2(totals.tax_total),
        total_ttc=_fmt2(totals.grand_total),
    )

    visual_pdf_bytes = HTML(string=html_content).write_pdf()
    xml_bytes = build_cii_xml(req)

    return generate_from_binary(
        visual_pdf_bytes,
        xml_bytes,
        flavor="factur-x",
        level="en16931",
        check_xsd=True,
        pdf_metadata={
            "author": req.seller.name,
            "keywords": f"Factur-X, EN 16931, {req.invoice_number}",
            "title": f"Facture {req.invoice_number}",
            "subject": f"Facture Factur-X 1.10 {req.invoice_number}",
        },
    )
