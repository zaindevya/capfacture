"""Plain-French translator for Factur-X errors (SWE-FTX-002, SWE-NFR-001)."""

from __future__ import annotations

from app.modules.facturx.schemas import ValidationIssue

_RULE_CATALOG_FR: dict[str, tuple[str, str]] = {
    "BR-01": (
        "L'identifiant de profil normatif Factur-X (EN 16931) est absent.",
        (
            "Renseignez l'identifiant de profil « urn:cen.eu:en16931:2017 » "
            "dans l'en-tête du document."
        ),
    ),
    "BR-02": (
        "Le numéro de facture est absent.",
        "Indiquez un numéro de facture unique et non vide.",
    ),
    "BR-06": (
        "La raison sociale du vendeur est absente.",
        "Renseignez le nom ou la raison sociale complète de l'entreprise émettrice.",
    ),
    "BR-07": (
        "La raison sociale de l'acheteur est absente.",
        "Renseignez le nom ou la raison sociale complète du client destinataire.",
    ),
    "BR-CO-10": (
        "La somme des montants nets des lignes ne correspond pas au total HT de la facture.",
        (
            "Vérifiez que le total HT de l'en-tête est égal à la somme des montants HT "
            "de chaque ligne."
        ),
    ),
    "BR-CO-15": (
        "Le montant total TTC ne correspond pas à la somme du total HT et du total de TVA.",
        "Recalculez le net à payer TTC afin qu'il soit égal au total HT augmenté du total de TVA.",
    ),
    "BR-S-08": (
        (
            "Le montant de TVA calculé pour un taux standard est incohérent "
            "avec la base HT et le taux appliqué."
        ),
        "Vérifiez l'arrondi et le calcul de la TVA pour chaque tranche de taux.",
    ),
    "BR-FR-CTC-01": (
        "Le numéro SIREN (9 chiffres) du vendeur ou de l'acheteur est manquant ou invalide.",
        "Renseignez un SIREN français valide à 9 chiffres pour le vendeur et pour l'acheteur.",
    ),
    "BR-FR-CTC-02": (
        (
            "Les mentions légales françaises obligatoires (conditions de paiement, "
            "pénalités/40 € ou nature de l'opération) sont absentes."
        ),
        (
            "Ajoutez la nature de l'opération (biens, services ou mixte) ainsi que les "
            "mentions de paiement et d'indemnité forfaitaire de 40 €."
        ),
    ),
    "BR-FR-CTC-03": (
        (
            "Le numéro de TVA intracommunautaire du vendeur est invalide ou le total "
            "de TVA ne correspond pas au détail par taux."
        ),
        (
            "Vérifiez le numéro de TVA français du vendeur (format FR + clé + SIREN) "
            "et la somme des montants de TVA."
        ),
    ),
}


def translate_container_issue(code: str, *, severity: str = "ERROR") -> ValidationIssue:
    """Translate Stage 1 container/attachment codes into plain French."""
    if code == "NO_EMBEDDED_XML":
        return ValidationIssue(
            rule_id="NO_EMBEDDED_XML",
            stage="container",
            severity="ERROR",
            message_fr=(
                "Ce fichier PDF ne contient aucune donnée XML Factur-X intégrée. "
                "Il s'agit d'un PDF visuel simple."
            ),
            remediation_fr=(
                "Générez un PDF/A-3 embarquant le fichier factur-x.xml conforme à la norme "
                "EN 16931 ou utilisez l'onglet « Générer un spécimen Factur-X »."
            ),
        )
    if code in {"MISSING_PDFA3_METADATA", "PDFA3_METADATA_MISSING"}:
        return ValidationIssue(
            rule_id="MISSING_PDFA3_METADATA",
            stage="container",
            severity="ERROR",
            message_fr=(
                "Le fichier PDF embarque un XML mais ne possède pas les métadonnées XMP "
                "de conformité PDF/A-3 (pdfaid:part=3, pdfaid:conformance A/B/U et "
                "déclaration Factur-X)."
            ),
            remediation_fr=(
                "Générez un conteneur PDF/A-3 complet (A, B ou U) incluant les métadonnées "
                "XMP PDF/A-3 et l'extension Factur-X avant de le transmettre."
            ),
        )
    return ValidationIssue(
        rule_id=code,
        stage="container",
        severity="WARNING" if severity == "WARNING" else "ERROR",
        message_fr="Le conteneur PDF/A-3 présente une anomalie de structure.",
        remediation_fr="Vérifiez l'intégrité du fichier PDF/A-3 et de sa pièce jointe XML.",
    )


def translate_doctype_forbidden() -> ValidationIssue:
    """Translate XXE / DOCTYPE / ENTITY rejection into plain French."""
    return ValidationIssue(
        rule_id="XML_DOCTYPE_FORBIDDEN",
        stage="xsd",
        severity="ERROR",
        message_fr=(
            "Le fichier XML contient une déclaration interdite (DOCTYPE ou ENTITY) "
            "bloquée par mesure de sécurité."
        ),
        remediation_fr=(
            "Supprimez toute déclaration DOCTYPE ou ENTITY du fichier XML CII "
            "avant de relancer la validation."
        ),
    )


def translate_xsd_error() -> ValidationIssue:
    """Translate Stage 2 CII XSD schema failures into plain French without raw XML/XPath."""
    return ValidationIssue(
        rule_id="XSD_SCHEMA_ERROR",
        stage="xsd",
        severity="ERROR",
        message_fr=(
            "La structure du fichier XML ne respecte pas le schéma officiel "
            "UN/CEFACT CII D16B (Factur-X)."
        ),
        remediation_fr=(
            "Contrôlez l'ordre des balises, les formats de dates (AAAAMMJJ) "
            "et les champs obligatoires du standard EN 16931."
        ),
    )


def translate_schematron_rule(rule_id: str, *, flag: str = "fatal") -> ValidationIssue:
    """Translate a Stage 3 SVRL rule ID into plain French with zero raw XPath."""
    severity: str = "WARNING" if flag.lower() in {"warning", "warn"} else "ERROR"
    normalized_id = rule_id.strip() or "SCHEMATRON_RULE"

    if normalized_id in _RULE_CATALOG_FR:
        message_fr, remediation_fr = _RULE_CATALOG_FR[normalized_id]
    else:
        message_fr = f"La règle de gestion {normalized_id} n'est pas respectée dans le document."
        remediation_fr = (
            "Vérifiez la cohérence des montants, des identifiants SIREN/TVA "
            "et des mentions obligatoires."
        )

    return ValidationIssue(
        rule_id=normalized_id,
        stage="schematron",
        severity="WARNING" if severity == "WARNING" else "ERROR",
        message_fr=message_fr,
        remediation_fr=remediation_fr,
    )
