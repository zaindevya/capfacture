"""Pydantic v2 schemas and French validation error formatting for Module 4."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field, ValidationError, field_validator, model_validator

from app.modules.cleaner.validators import (
    compute_french_tva,
    validate_french_tva,
    validate_siren,
    validate_siret,
)

ALLOWED_VAT_RATES = {Decimal("0"), Decimal("5.5"), Decimal("10"), Decimal("20")}

StageStatus = Literal["PASSED", "FAILED", "SKIPPED"]


class PostalAddress(BaseModel):
    """Postal address for seller, buyer, or delivery location."""

    line1: str = Field(..., min_length=1, max_length=200)
    postal_code: str = Field(..., min_length=2, max_length=16)
    city: str = Field(..., min_length=1, max_length=100)
    country_code: str = Field(default="FR", min_length=2, max_length=2)

    @field_validator("line1", "city", mode="before")
    @classmethod
    def _strip_text(cls, v: object) -> object:
        return v.strip() if isinstance(v, str) else v

    @field_validator("country_code", mode="before")
    @classmethod
    def _normalize_country(cls, v: object) -> object:
        if isinstance(v, str):
            return v.strip().upper()
        return v

    @model_validator(mode="after")
    def _check_fr_postal_code(self) -> PostalAddress:
        self.postal_code = self.postal_code.strip()
        if self.country_code == "FR" and (
            len(self.postal_code) != 5 or not self.postal_code.isdigit()
        ):
            raise ValueError("Le code postal français doit contenir exactement 5 chiffres.")
        return self


class SellerParty(BaseModel):
    """French B2B seller party."""

    name: str = Field(..., min_length=1, max_length=200)
    siren: str = Field(..., min_length=9, max_length=9)
    siret: str | None = Field(default=None, min_length=14, max_length=14)
    tva_intra: str | None = Field(default=None, max_length=20)
    address: PostalAddress

    @field_validator("name", mode="before")
    @classmethod
    def _strip_name(cls, v: object) -> object:
        return v.strip() if isinstance(v, str) else v

    @field_validator("siren", mode="before")
    @classmethod
    def _clean_siren(cls, v: object) -> object:
        if isinstance(v, str):
            return v.replace(" ", "").strip()
        return v

    @field_validator("siren")
    @classmethod
    def _check_siren(cls, v: str) -> str:
        if not validate_siren(v):
            raise ValueError("Le SIREN vendeur est invalide (9 chiffres, clé de Luhn requise).")
        return v

    @field_validator("siret", mode="before")
    @classmethod
    def _clean_siret(cls, v: object) -> object:
        if isinstance(v, str):
            cleaned = v.replace(" ", "").strip()
            return cleaned or None
        return v

    @field_validator("tva_intra", mode="before")
    @classmethod
    def _clean_tva(cls, v: object) -> object:
        if isinstance(v, str):
            cleaned = v.replace(" ", "").strip().upper()
            return cleaned or None
        return v

    @model_validator(mode="after")
    def _check_siret_and_tva(self) -> SellerParty:
        if self.siret is not None:
            if not validate_siret(self.siret):
                raise ValueError("Le SIRET vendeur est invalide.")
            if not self.siret.startswith(self.siren):
                raise ValueError("Le SIRET vendeur doit commencer par le SIREN vendeur.")
        if self.tva_intra is not None:
            if not validate_french_tva(self.tva_intra):
                raise ValueError("Le numéro de TVA intracommunautaire vendeur est invalide.")
        else:
            self.tva_intra = compute_french_tva(self.siren)
        return self


class BuyerParty(BaseModel):
    """French B2B buyer party."""

    name: str = Field(..., min_length=1, max_length=200)
    siren: str = Field(..., min_length=9, max_length=9)
    billing_address: PostalAddress
    delivery_address: PostalAddress | None = None

    @field_validator("name", mode="before")
    @classmethod
    def _strip_name(cls, v: object) -> object:
        return v.strip() if isinstance(v, str) else v

    @field_validator("siren", mode="before")
    @classmethod
    def _clean_siren(cls, v: object) -> object:
        if isinstance(v, str):
            return v.replace(" ", "").strip()
        return v

    @field_validator("siren")
    @classmethod
    def _check_siren(cls, v: str) -> str:
        if not validate_siren(v):
            raise ValueError("Le SIREN acheteur est invalide (9 chiffres, clé de Luhn requise).")
        return v


class InvoiceLineItem(BaseModel):
    """Single invoice line item."""

    description: str = Field(..., min_length=1, max_length=500)
    quantity: Decimal = Field(..., gt=Decimal("0"))
    unit_code: Literal["C62", "HUR", "DAY"] = "C62"
    unit_price_ht: Decimal = Field(..., ge=Decimal("0"))
    vat_rate: Decimal = Field(...)

    @field_validator("description", mode="before")
    @classmethod
    def _strip_desc(cls, v: object) -> object:
        return v.strip() if isinstance(v, str) else v

    @field_validator("vat_rate")
    @classmethod
    def _check_vat_rate(cls, v: Decimal) -> Decimal:
        if v not in ALLOWED_VAT_RATES:
            raise ValueError("Le taux de TVA doit être 0 %, 5,5 %, 10 % ou 20 %.")
        return v


class FacturXInvoiceRequest(BaseModel):
    """Structured French B2B invoice input for Factur-X 1.10 EN 16931 generation."""

    invoice_number: str = Field(..., min_length=1, max_length=64)
    issue_date: date
    due_date: date
    currency: Literal["EUR"] = "EUR"
    operation_nature: Literal["livraison_biens", "prestation_services", "operations_mixtes"]
    tva_sur_debits: bool = False
    payment_terms: str = Field(
        default="Paiement à 30 jours fin de mois.",
        min_length=1,
        max_length=500,
    )
    late_penalty_mention: str = Field(
        default="Pénalités de retard : 3 fois le taux d'intérêt légal.",
        min_length=1,
        max_length=500,
    )
    recovery_40_eur_mention: str = Field(
        default="Indemnité forfaitaire pour frais de recouvrement : 40 € (Art. L441-10 C. com.).",
        min_length=1,
        max_length=500,
    )
    seller: SellerParty
    buyer: BuyerParty
    lines: list[InvoiceLineItem] = Field(..., min_length=1, max_length=500)

    @field_validator("invoice_number", mode="before")
    @classmethod
    def _strip_inv_num(cls, v: object) -> object:
        return v.strip() if isinstance(v, str) else v

    @model_validator(mode="after")
    def _check_dates(self) -> FacturXInvoiceRequest:
        if self.due_date < self.issue_date:
            raise ValueError(
                "La date d'échéance doit être postérieure ou égale à la date d'émission."
            )
        return self


class StageResult(BaseModel):
    """Result of one validation stage."""

    status: StageStatus
    label_fr: str
    detail_fr: str


class ValidationIssue(BaseModel):
    """Plain-French validation error or warning."""

    rule_id: str
    stage: Literal["container", "xsd", "schematron"]
    severity: Literal["ERROR", "WARNING"]
    message_fr: str
    remediation_fr: str


class FacturXStages(BaseModel):
    """All three stages of the Factur-X validation pipeline."""

    container: StageResult
    xsd: StageResult
    schematron: StageResult


class FacturXValidationResult(BaseModel):
    """Structured response for POST /api/v1/facturx/validate."""

    valid: bool
    profile_detected: str | None
    stages: FacturXStages
    errors: list[ValidationIssue]
    warnings: list[ValidationIssue]


_FIELD_LABELS_FR: dict[str, str] = {
    "invoice_number": "Numéro de facture",
    "issue_date": "Date d'émission",
    "due_date": "Date d'échéance",
    "currency": "Devise",
    "operation_nature": "Nature de l'opération",
    "tva_sur_debits": "Option TVA d'après les débits",
    "payment_terms": "Conditions de paiement",
    "late_penalty_mention": "Mention pénalités de retard",
    "recovery_40_eur_mention": "Mention indemnité forfaitaire 40 €",
    "seller": "Vendeur",
    "seller.name": "Raison sociale vendeur",
    "seller.siren": "SIREN vendeur",
    "seller.siret": "SIRET vendeur",
    "seller.tva_intra": "TVA intracommunautaire vendeur",
    "seller.address": "Adresse vendeur",
    "seller.address.line1": "Rue vendeur",
    "seller.address.postal_code": "Code postal vendeur",
    "seller.address.city": "Ville vendeur",
    "seller.address.country_code": "Code pays vendeur",
    "buyer": "Acheteur",
    "buyer.name": "Raison sociale acheteur",
    "buyer.siren": "SIREN acheteur",
    "buyer.billing_address": "Adresse de facturation acheteur",
    "buyer.billing_address.line1": "Rue acheteur",
    "buyer.billing_address.postal_code": "Code postal acheteur",
    "buyer.billing_address.city": "Ville acheteur",
    "buyer.billing_address.country_code": "Code pays acheteur",
    "buyer.delivery_address": "Adresse de livraison",
    "lines": "Lignes de facture",
}


def _label_for_loc(loc: tuple[str | int, ...]) -> str:
    parts = [str(p) for p in loc if not isinstance(p, int)]
    key = ".".join(parts)
    if key in _FIELD_LABELS_FR:
        return _FIELD_LABELS_FR[key]
    if parts and parts[-1] in {"description", "quantity", "unit_code", "unit_price_ht", "vat_rate"}:
        line_map = {
            "description": "Désignation de ligne",
            "quantity": "Quantité",
            "unit_code": "Unité",
            "unit_price_ht": "Prix unitaire HT",
            "vat_rate": "Taux de TVA",
        }
        return line_map[parts[-1]]
    return key or "Données de facture"


def _translate_pydantic_error(err_type: str, msg: str) -> str:
    if err_type == "missing":
        return "Champ obligatoire manquant."
    if err_type in {"string_too_short", "too_short"}:
        return "Ce champ ne peut pas être vide."
    if err_type == "too_long":
        return "Trop d'éléments : la facture est limitée à 500 lignes."
    if err_type == "string_too_long":
        return "Ce champ dépasse la longueur maximale autorisée."
    if err_type == "value_error":
        cleaned = msg.removeprefix("Value error, ").strip()
        return cleaned
    if err_type in {"date_from_datetime_inexact", "date_parsing"}:
        return "Format de date invalide (attendu : AAAA-MM-JJ)."
    if err_type == "decimal_parsing":
        return "Valeur numérique invalide."
    if err_type == "greater_than":
        return "La valeur doit être strictement positive."
    if err_type == "greater_than_equal":
        return "La valeur doit être positive ou nulle."
    if err_type == "literal_error":
        return "Valeur non autorisée pour ce champ."
    return "Valeur invalide."


def format_pydantic_errors_fr(exc: ValidationError) -> tuple[str, list[dict[str, str]]]:
    """Convert Pydantic ValidationError into a French summary and field-level list."""
    field_errors: list[dict[str, str]] = []
    for err in exc.errors():
        loc = err.get("loc", ())
        field_path = ".".join(str(p) for p in loc)
        label = _label_for_loc(loc)
        message_fr = _translate_pydantic_error(str(err.get("type", "")), str(err.get("msg", "")))
        field_errors.append({"field": field_path, "label": label, "message": message_fr})

    summary_parts = [f"{item['label']} : {item['message']}" for item in field_errors[:3]]
    summary = "Données de facture invalides — " + " ; ".join(summary_parts)
    if len(field_errors) > 3:
        summary += f" (+{len(field_errors) - 3} autre(s) erreur(s))."
    return summary, field_errors
