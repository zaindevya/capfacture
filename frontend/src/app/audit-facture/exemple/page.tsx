import type { Metadata } from "next";
import Link from "next/link";
import { ArrowLeft, Eye } from "lucide-react";

import { AuditScorecard } from "@/components/audit/audit-scorecard";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import type { AuditRuleEvaluation } from "@/lib/api";

const SAMPLE_EVALUATION: AuditRuleEvaluation = {
  overall_score: 75,
  green_count: 7,
  amber_count: 2,
  red_count: 2,
  rules: [
    {
      rule_id: "CGI_2027_BUYER_SIREN",
      category: "MENTIONS_2027",
      label_fr: "Numéro SIREN du client (9 chiffres)",
      legal_basis: "Art. 242 nonies A CGI / Décret 2022-1299",
      status: "RED",
      explanation_fr: "Le numéro SIREN du client est absent de la facture.",
      recommendation_fr:
        "Ajoutez obligatoirement le numéro SIREN à 9 chiffres du client (indispensable pour le routage par votre Plateforme Agréée).",
    },
    {
      rule_id: "CGI_2027_DELIVERY_ADDRESS",
      category: "MENTIONS_2027",
      label_fr: "Adresse de livraison des biens",
      legal_basis: "Art. 242 nonies A CGI / Décret 2022-1299",
      status: "AMBER",
      explanation_fr: "Aucune adresse de livraison distincte n'est mentionnée pour cette opération.",
      recommendation_fr:
        "Si la livraison est effectuée à une adresse différente de l'adresse de facturation, ajoutez l'adresse de livraison sur la facture.",
    },
    {
      rule_id: "CGI_2027_OPERATION_NATURE",
      category: "MENTIONS_2027",
      label_fr: "Nature de l'opération",
      legal_basis: "Art. 242 nonies A CGI / Décret 2022-1299",
      status: "RED",
      explanation_fr:
        "La mention explicite de la nature de l'opération (« livraison de biens », « prestation de services » ou « opérations mixtes ») est absente.",
      recommendation_fr:
        "Ajoutez une mention explicite précisant s'il s'agit d'une livraison de biens, d'une prestation de services ou d'opérations mixtes.",
    },
    {
      rule_id: "CGI_2027_TVA_DEBITS",
      category: "MENTIONS_2027",
      label_fr: "Option TVA d'après les débits",
      legal_basis: "Art. 242 nonies A CGI / Décret 2022-1299",
      status: "AMBER",
      explanation_fr:
        "La mention relative au paiement de la TVA d'après les débits n'apparaît pas.",
      recommendation_fr:
        "Si vous avez opté pour le paiement de la TVA d'après les débits, cette mention est obligatoire ; sinon, aucune action requise.",
    },
    {
      rule_id: "B2B_SELLER_IDENTITY",
      category: "MENTIONS_B2B",
      label_fr: "Identité et SIREN de l'émetteur",
      legal_basis: "Art. 242 nonies A CGI",
      status: "GREEN",
      explanation_fr: "La raison sociale et le SIREN de l'émetteur sont présents et valides.",
      recommendation_fr: "Aucune action requise.",
    },
    {
      rule_id: "B2B_INVOICE_NUM_DATE",
      category: "MENTIONS_B2B",
      label_fr: "Numéro de facture et date d'émission",
      legal_basis: "Art. 242 nonies A CGI",
      status: "GREEN",
      explanation_fr: "Le numéro séquentiel et la date d'émission sont présents.",
      recommendation_fr: "Aucune action requise.",
    },
    {
      rule_id: "B2B_BUYER_IDENTITY",
      category: "MENTIONS_B2B",
      label_fr: "Identité et adresse de facturation du client",
      legal_basis: "Art. 242 nonies A CGI",
      status: "GREEN",
      explanation_fr: "Le nom et l'adresse de facturation du client sont renseignés.",
      recommendation_fr: "Aucune action requise.",
    },
    {
      rule_id: "B2B_AMOUNTS_ARITHMETIC",
      category: "MENTIONS_B2B",
      label_fr: "Totaux HT, TVA, TTC et cohérence arithmétique",
      legal_basis: "Art. 242 nonies A CGI",
      status: "GREEN",
      explanation_fr:
        "Les montants HT, TVA et TTC sont présents et arithmétiquement cohérents.",
      recommendation_fr: "Aucune action requise.",
    },
    {
      rule_id: "B2B_DUE_DATE",
      category: "MENTIONS_B2B",
      label_fr: "Date d'échéance de paiement",
      legal_basis: "Art. L441-9 C. com.",
      status: "GREEN",
      explanation_fr: "La date limite de paiement est mentionnée.",
      recommendation_fr: "Aucune action requise.",
    },
    {
      rule_id: "B2B_LATE_PENALTIES",
      category: "MENTIONS_B2B",
      label_fr: "Taux des pénalités de retard",
      legal_basis: "Art. L441-9 C. com.",
      status: "GREEN",
      explanation_fr: "La mention relative aux pénalités de retard est présente.",
      recommendation_fr: "Aucune action requise.",
    },
    {
      rule_id: "B2B_RECOVERY_40_EUR",
      category: "MENTIONS_B2B",
      label_fr: "Indemnité forfaitaire de recouvrement (40 €)",
      legal_basis: "Art. L441-9 & D441-5 C. com.",
      status: "GREEN",
      explanation_fr: "La mention de l'indemnité forfaitaire de 40 € est présente.",
      recommendation_fr: "Aucune action requise.",
    },
  ],
};

export const metadata: Metadata = {
  title: "Exemple d'audit de facture PDF",
};

export default function AuditFactureExemplePage() {
  return (
    <div className="mx-auto max-w-5xl space-y-6 px-4 py-8 sm:px-6">
      <div className="flex flex-col justify-between gap-4 border-b border-slate-200 pb-5 sm:flex-row sm:items-center">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">
            Exemple d&apos;audit de conformité
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            Atelier Horizon Conseil SAS → Studio Lumière SARL · Facture FAC-2026-0418 ·
            2&nbsp;400,00&nbsp;€&nbsp;HT / 2&nbsp;880,00&nbsp;€&nbsp;TTC
          </p>
        </div>

        <div className="flex shrink-0 flex-wrap items-center gap-2.5 sm:flex-nowrap">
          <Button asChild variant="outline" size="sm">
            <Link href="/audit-facture">
              <ArrowLeft className="h-4 w-4" aria-hidden="true" />
              Retour
            </Link>
          </Button>
          <Button asChild variant="primary" size="sm">
            <Link href="/audit-facture">Auditer ma propre facture PDF</Link>
          </Button>
        </div>
      </div>

      <Alert className="border-blue-200 bg-blue-50/70 text-blue-950">
        <Eye className="h-4 w-4 text-blue-700" aria-hidden="true" />
        <AlertTitle>Aperçu de démonstration</AlertTitle>
        <AlertDescription>
          Exemple d&apos;audit (facture fictive — aucun fichier transmis, votre audit gratuit reste
          intact).
        </AlertDescription>
      </Alert>

      <AuditScorecard evaluation={SAMPLE_EVALUATION} />
    </div>
  );
}
