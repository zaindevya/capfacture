"""Deterministic CGI 2027 & French B2B invoice compliance rule engine (SWE-AUD-002)."""

from __future__ import annotations

import re
from typing import Literal

from pydantic import BaseModel

from app.modules.auditor.extractor import InvoiceExtraction
from app.modules.cleaner.validators import validate_siren, validate_siret

RuleStatus = Literal["GREEN", "AMBER", "RED"]
RuleCategory = Literal["MENTIONS_2027", "MENTIONS_B2B"]

_NON_DIGIT_RE = re.compile(r"\D+")


class RuleResult(BaseModel):
    """Single deterministic compliance check result."""

    rule_id: str
    category: RuleCategory
    label_fr: str
    legal_basis: str
    status: RuleStatus
    explanation_fr: str
    recommendation_fr: str


class AuditEvaluation(BaseModel):
    """Aggregated compliance scorecard and rule-by-rule evaluation."""

    overall_score: int
    green_count: int
    amber_count: int
    red_count: int
    rules: list[RuleResult]


def _extract_valid_siren(raw_identifier: str | None) -> str | None:
    """Return a valid 9-digit Luhn SIREN from a SIREN or 14-digit SIRET, else None."""
    if not raw_identifier:
        return None
    digits = _NON_DIGIT_RE.sub("", raw_identifier)
    if len(digits) == 9 and validate_siren(digits):
        return digits
    if len(digits) == 14 and validate_siret(digits):
        siren_part = digits[:9]
        if validate_siren(siren_part):
            return siren_part
    return None


def _eval_buyer_siren(extraction: InvoiceExtraction) -> RuleResult:
    valid_siren = _extract_valid_siren(extraction.buyer_siren)
    if valid_siren is not None:
        return RuleResult(
            rule_id="CGI_2027_BUYER_SIREN",
            category="MENTIONS_2027",
            label_fr="Numéro SIREN du client (9 chiffres)",
            legal_basis="Art. 242 nonies A CGI / Décret 2022-1299",
            status="GREEN",
            explanation_fr="Le numéro SIREN de l'acheteur est présent et valide (contrôle Luhn).",
            recommendation_fr="Aucune action requise.",
        )
    if extraction.buyer_siren and extraction.buyer_siren.strip():
        return RuleResult(
            rule_id="CGI_2027_BUYER_SIREN",
            category="MENTIONS_2027",
            label_fr="Numéro SIREN du client (9 chiffres)",
            legal_basis="Art. 242 nonies A CGI / Décret 2022-1299",
            status="RED",
            explanation_fr=(
                "L'identifiant client détecté ne correspond pas à un numéro SIREN valide "
                "(9 chiffres avec clé Luhn)."
            ),
            recommendation_fr=(
                "Vérifiez et corrigez le numéro SIREN à 9 chiffres de votre client "
                "avant l'émission en facturation électronique."
            ),
        )
    return RuleResult(
        rule_id="CGI_2027_BUYER_SIREN",
        category="MENTIONS_2027",
        label_fr="Numéro SIREN du client (9 chiffres)",
        legal_basis="Art. 242 nonies A CGI / Décret 2022-1299",
        status="RED",
        explanation_fr="Le numéro SIREN du client est absent de la facture.",
        recommendation_fr=(
            "Ajoutez obligatoirement le numéro SIREN à 9 chiffres du client "
            "(indispensable pour le routage par votre Plateforme Agréée)."
        ),
    )


def _eval_delivery_address(extraction: InvoiceExtraction) -> RuleResult:
    has_delivery = bool(extraction.delivery_address and extraction.delivery_address.strip())
    if extraction.operation_nature == "prestation_services":
        return RuleResult(
            rule_id="CGI_2027_DELIVERY_ADDRESS",
            category="MENTIONS_2027",
            label_fr="Adresse de livraison des biens",
            legal_basis="Art. 242 nonies A CGI / Décret 2022-1299",
            status="GREEN",
            explanation_fr=(
                "Prestation de services uniquement : l'adresse de livraison n'est pas requise."
            ),
            recommendation_fr="Aucune action requise.",
        )

    if has_delivery:
        return RuleResult(
            rule_id="CGI_2027_DELIVERY_ADDRESS",
            category="MENTIONS_2027",
            label_fr="Adresse de livraison des biens",
            legal_basis="Art. 242 nonies A CGI / Décret 2022-1299",
            status="GREEN",
            explanation_fr="L'adresse de livraison est explicitement renseignée sur la facture.",
            recommendation_fr="Aucune action requise.",
        )

    if extraction.has_distinct_delivery_hint:
        return RuleResult(
            rule_id="CGI_2027_DELIVERY_ADDRESS",
            category="MENTIONS_2027",
            label_fr="Adresse de livraison des biens",
            legal_basis="Art. 242 nonies A CGI / Décret 2022-1299",
            status="RED",
            explanation_fr=(
                "La facture suggère une livraison distincte de l'adresse de facturation, "
                "mais l'adresse de livraison est absente."
            ),
            recommendation_fr=(
                "Indiquez explicitement l'adresse complète de livraison des biens "
                "lorsqu'elle diffère de l'adresse de facturation."
            ),
        )

    return RuleResult(
        rule_id="CGI_2027_DELIVERY_ADDRESS",
        category="MENTIONS_2027",
        label_fr="Adresse de livraison des biens",
        legal_basis="Art. 242 nonies A CGI / Décret 2022-1299",
        status="AMBER",
        explanation_fr=(
            "Aucune adresse de livraison distincte n'est mentionnée pour cette opération."
        ),
        recommendation_fr=(
            "Si la livraison est effectuée à une adresse différente de l'adresse de facturation, "
            "ajoutez l'adresse de livraison sur la facture."
        ),
    )


def _eval_operation_nature(extraction: InvoiceExtraction) -> RuleResult:
    if extraction.operation_nature in {
        "livraison_biens",
        "prestation_services",
        "operations_mixtes",
    }:
        return RuleResult(
            rule_id="CGI_2027_OPERATION_NATURE",
            category="MENTIONS_2027",
            label_fr="Nature de l'opération",
            legal_basis="Art. 242 nonies A CGI / Décret 2022-1299",
            status="GREEN",
            explanation_fr="La catégorie d'opération (biens, services ou mixte) est précisée.",
            recommendation_fr="Aucune action requise.",
        )
    return RuleResult(
        rule_id="CGI_2027_OPERATION_NATURE",
        category="MENTIONS_2027",
        label_fr="Nature de l'opération",
        legal_basis="Art. 242 nonies A CGI / Décret 2022-1299",
        status="RED",
        explanation_fr=(
            "La mention explicite de la nature de l'opération (« livraison de biens », "
            "« prestation de services » ou « opérations mixtes ») est absente."
        ),
        recommendation_fr=(
            "Ajoutez une mention explicite précisant s'il s'agit d'une livraison de biens, "
            "d'une prestation de services ou d'opérations mixtes."
        ),
    )


def _eval_tva_sur_debits(extraction: InvoiceExtraction) -> RuleResult:
    if extraction.tva_sur_debits_mention:
        return RuleResult(
            rule_id="CGI_2027_TVA_DEBITS",
            category="MENTIONS_2027",
            label_fr="Option TVA d'après les débits",
            legal_basis="Art. 242 nonies A CGI / Décret 2022-1299",
            status="GREEN",
            explanation_fr=(
                "La mention « Option pour le paiement de la TVA d'après les débits » est présente."
            ),
            recommendation_fr="Aucune action requise.",
        )

    if extraction.operation_nature == "livraison_biens":
        return RuleResult(
            rule_id="CGI_2027_TVA_DEBITS",
            category="MENTIONS_2027",
            label_fr="Option TVA d'après les débits",
            legal_basis="Art. 242 nonies A CGI / Décret 2022-1299",
            status="GREEN",
            explanation_fr=(
                "Livraison de biens : la TVA est exigible à la livraison, l'option sur les débits "
                "n'est pas concernée."
            ),
            recommendation_fr="Aucune action requise.",
        )

    # IMPORTANT: Never return RED solely for absence of TVA sur les débits (SWE-AUD-002)
    return RuleResult(
        rule_id="CGI_2027_TVA_DEBITS",
        category="MENTIONS_2027",
        label_fr="Option TVA d'après les débits",
        legal_basis="Art. 242 nonies A CGI / Décret 2022-1299",
        status="AMBER",
        explanation_fr=(
            "La mention relative au paiement de la TVA d'après les débits n'apparaît pas."
        ),
        recommendation_fr=(
            "Si vous avez opté pour le paiement de la TVA d'après les débits, cette mention est "
            "obligatoire ; sinon, aucune action requise."
        ),
    )


def _eval_seller_identity(extraction: InvoiceExtraction) -> RuleResult:
    has_name = bool(extraction.seller_name and extraction.seller_name.strip())
    valid_siren = _extract_valid_siren(extraction.seller_siren) is not None
    if has_name and valid_siren:
        return RuleResult(
            rule_id="B2B_SELLER_IDENTITY",
            category="MENTIONS_B2B",
            label_fr="Identité et SIREN de l'émetteur",
            legal_basis="Art. 242 nonies A CGI",
            status="GREEN",
            explanation_fr="La raison sociale et le SIREN de l'émetteur sont présents et valides.",
            recommendation_fr="Aucune action requise.",
        )
    if valid_siren and not has_name:
        return RuleResult(
            rule_id="B2B_SELLER_IDENTITY",
            category="MENTIONS_B2B",
            label_fr="Identité et SIREN de l'émetteur",
            legal_basis="Art. 242 nonies A CGI",
            status="AMBER",
            explanation_fr=(
                "Le SIREN émetteur est valide mais la raison sociale n'a pas été détectée."
            ),
            recommendation_fr=(
                "Vérifiez que votre dénomination sociale apparaît clairement en en-tête."
            ),
        )
    return RuleResult(
        rule_id="B2B_SELLER_IDENTITY",
        category="MENTIONS_B2B",
        label_fr="Identité et SIREN de l'émetteur",
        legal_basis="Art. 242 nonies A CGI",
        status="RED",
        explanation_fr="Le SIREN de l'émetteur est manquant ou invalide.",
        recommendation_fr=(
            "Affichez votre raison sociale complète et votre numéro SIREN/SIRET valide."
        ),
    )


def _eval_invoice_num_and_date(extraction: InvoiceExtraction) -> RuleResult:
    has_num = bool(extraction.invoice_number and extraction.invoice_number.strip())
    has_date = bool(extraction.issue_date and extraction.issue_date.strip())
    if has_num and has_date:
        return RuleResult(
            rule_id="B2B_INVOICE_NUM_DATE",
            category="MENTIONS_B2B",
            label_fr="Numéro de facture et date d'émission",
            legal_basis="Art. 242 nonies A CGI",
            status="GREEN",
            explanation_fr="Le numéro séquentiel et la date d'émission sont présents.",
            recommendation_fr="Aucune action requise.",
        )
    if has_num or has_date:
        return RuleResult(
            rule_id="B2B_INVOICE_NUM_DATE",
            category="MENTIONS_B2B",
            label_fr="Numéro de facture et date d'émission",
            legal_basis="Art. 242 nonies A CGI",
            status="AMBER",
            explanation_fr=(
                "L'un des deux éléments (numéro de facture ou date d'émission) n'a pas été détecté."
            ),
            recommendation_fr=(
                "Assurez-vous que le numéro unique séquentiel et la date d'émission figurent "
                "lisiblement sur la facture."
            ),
        )
    return RuleResult(
        rule_id="B2B_INVOICE_NUM_DATE",
        category="MENTIONS_B2B",
        label_fr="Numéro de facture et date d'émission",
        legal_basis="Art. 242 nonies A CGI",
        status="RED",
        explanation_fr="Le numéro de facture et la date d'émission sont absents.",
        recommendation_fr="Ajoutez un numéro de facture séquentiel et la date d'émission.",
    )


def _eval_buyer_identity(extraction: InvoiceExtraction) -> RuleResult:
    has_name = bool(extraction.buyer_name and extraction.buyer_name.strip())
    has_addr = bool(
        (extraction.billing_address and extraction.billing_address.strip())
        or (extraction.buyer_address and extraction.buyer_address.strip())
    )
    if has_name and has_addr:
        return RuleResult(
            rule_id="B2B_BUYER_IDENTITY",
            category="MENTIONS_B2B",
            label_fr="Identité et adresse de facturation du client",
            legal_basis="Art. 242 nonies A CGI",
            status="GREEN",
            explanation_fr="Le nom et l'adresse de facturation du client sont renseignés.",
            recommendation_fr="Aucune action requise.",
        )
    if has_name or has_addr:
        return RuleResult(
            rule_id="B2B_BUYER_IDENTITY",
            category="MENTIONS_B2B",
            label_fr="Identité et adresse de facturation du client",
            legal_basis="Art. 242 nonies A CGI",
            status="AMBER",
            explanation_fr="Le nom ou l'adresse de facturation du client est incomplet.",
            recommendation_fr=(
                "Complétez la raison sociale et l'adresse postale de facturation du client."
            ),
        )
    return RuleResult(
        rule_id="B2B_BUYER_IDENTITY",
        category="MENTIONS_B2B",
        label_fr="Identité et adresse de facturation du client",
        legal_basis="Art. 242 nonies A CGI",
        status="RED",
        explanation_fr="L'identité et l'adresse de facturation du client sont absentes.",
        recommendation_fr=(
            "Ajoutez la raison sociale et l'adresse complète de facturation du client."
        ),
    )


def _eval_amounts_arithmetic(extraction: InvoiceExtraction) -> RuleResult:
    ht = extraction.total_ht
    tva = extraction.total_tva
    ttc = extraction.total_ttc
    if ht is None or tva is None or ttc is None:
        return RuleResult(
            rule_id="B2B_AMOUNTS_ARITHMETIC",
            category="MENTIONS_B2B",
            label_fr="Totaux HT, TVA, TTC et cohérence arithmétique",
            legal_basis="Art. 242 nonies A CGI",
            status="RED",
            explanation_fr="Un ou plusieurs montants totaux (HT, TVA, TTC) sont manquants.",
            recommendation_fr=(
                "Affichez distinctement le total HT, le montant de TVA et le total TTC."
            ),
        )
    diff = abs((ht + tva) - ttc)
    if diff <= 0.02:
        return RuleResult(
            rule_id="B2B_AMOUNTS_ARITHMETIC",
            category="MENTIONS_B2B",
            label_fr="Totaux HT, TVA, TTC et cohérence arithmétique",
            legal_basis="Art. 242 nonies A CGI",
            status="GREEN",
            explanation_fr=(
                "Les montants HT, TVA et TTC sont présents et arithmétiquement cohérents."
            ),
            recommendation_fr="Aucune action requise.",
        )
    return RuleResult(
        rule_id="B2B_AMOUNTS_ARITHMETIC",
        category="MENTIONS_B2B",
        label_fr="Totaux HT, TVA, TTC et cohérence arithmétique",
        legal_basis="Art. 242 nonies A CGI",
        status="RED",
        explanation_fr=(
            f"Écart arithmétique détecté entre HT + TVA ({ht + tva:.2f}) et TTC ({ttc:.2f})."
        ),
        recommendation_fr="Corrigez les totaux HT, TVA et TTC afin que HT + TVA = TTC.",
    )


def _eval_due_date(extraction: InvoiceExtraction) -> RuleResult:
    if extraction.due_date and extraction.due_date.strip():
        return RuleResult(
            rule_id="B2B_DUE_DATE",
            category="MENTIONS_B2B",
            label_fr="Date d'échéance de paiement",
            legal_basis="Art. L441-9 C. com.",
            status="GREEN",
            explanation_fr="La date limite de paiement est mentionnée.",
            recommendation_fr="Aucune action requise.",
        )
    return RuleResult(
        rule_id="B2B_DUE_DATE",
        category="MENTIONS_B2B",
        label_fr="Date d'échéance de paiement",
        legal_basis="Art. L441-9 C. com.",
        status="RED",
        explanation_fr="La date d'échéance de paiement est absente.",
        recommendation_fr="Indiquez la date à laquelle le règlement doit intervenir.",
    )


def _eval_late_penalties(extraction: InvoiceExtraction) -> RuleResult:
    if extraction.late_penalty_mention:
        return RuleResult(
            rule_id="B2B_LATE_PENALTIES",
            category="MENTIONS_B2B",
            label_fr="Taux des pénalités de retard",
            legal_basis="Art. L441-9 C. com.",
            status="GREEN",
            explanation_fr="La mention relative aux pénalités de retard est présente.",
            recommendation_fr="Aucune action requise.",
        )
    return RuleResult(
        rule_id="B2B_LATE_PENALTIES",
        category="MENTIONS_B2B",
        label_fr="Taux des pénalités de retard",
        legal_basis="Art. L441-9 C. com.",
        status="RED",
        explanation_fr="La mention des pénalités de retard exigibles est absente.",
        recommendation_fr=(
            "Ajoutez le taux des pénalités de retard applicable en cas de paiement après échéance."
        ),
    )


def _eval_recovery_40_eur(extraction: InvoiceExtraction) -> RuleResult:
    if extraction.recovery_40_eur_mention:
        return RuleResult(
            rule_id="B2B_RECOVERY_40_EUR",
            category="MENTIONS_B2B",
            label_fr="Indemnité forfaitaire de recouvrement (40 €)",
            legal_basis="Art. L441-9 & D441-5 C. com.",
            status="GREEN",
            explanation_fr="La mention de l'indemnité forfaitaire de 40 € est présente.",
            recommendation_fr="Aucune action requise.",
        )
    return RuleResult(
        rule_id="B2B_RECOVERY_40_EUR",
        category="MENTIONS_B2B",
        label_fr="Indemnité forfaitaire de recouvrement (40 €)",
        legal_basis="Art. L441-9 & D441-5 C. com.",
        status="RED",
        explanation_fr="L'indemnité forfaitaire pour frais de recouvrement de 40 € est absente.",
        recommendation_fr=(
            "Ajoutez : « Indemnité forfaitaire pour frais de recouvrement en cas de retard de "
            "paiement : 40 € »."
        ),
    )


def evaluate_invoice_compliance(extraction: InvoiceExtraction) -> AuditEvaluation:
    """Evaluate extracted invoice fields deterministically against CGI 2027 & B2B rules."""
    rules = [
        # 4 New Sept 1, 2027 Mentions
        _eval_buyer_siren(extraction),
        _eval_delivery_address(extraction),
        _eval_operation_nature(extraction),
        _eval_tva_sur_debits(extraction),
        # Legacy French B2B Mentions
        _eval_seller_identity(extraction),
        _eval_invoice_num_and_date(extraction),
        _eval_buyer_identity(extraction),
        _eval_amounts_arithmetic(extraction),
        _eval_due_date(extraction),
        _eval_late_penalties(extraction),
        _eval_recovery_40_eur(extraction),
    ]

    green_count = sum(1 for r in rules if r.status == "GREEN")
    amber_count = sum(1 for r in rules if r.status == "AMBER")
    red_count = sum(1 for r in rules if r.status == "RED")
    weighted = green_count * 1.0 + amber_count * 0.6
    overall_score = round((weighted / len(rules)) * 100)

    return AuditEvaluation(
        overall_score=overall_score,
        green_count=green_count,
        amber_count=amber_count,
        red_count=red_count,
        rules=rules,
    )
