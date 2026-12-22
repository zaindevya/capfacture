import type { BadgeProps } from "@/components/ui/badge";
import type { JobStatus } from "@/lib/api";

export interface StatusPresentation {
  label: string;
  detail?: string;
  variant: NonNullable<BadgeProps["variant"]>;
  category: "valid" | "review" | "closed";
}

export function getRowStatusPresentation(status: string): StatusPresentation {
  switch (status) {
    case "VALID":
      return {
        label: "Valide",
        variant: "success",
        category: "valid",
      };
    case "FUZZY_MATCH":
      return {
        label: "Correspondance probable",
        detail: "Rapprochement par raison sociale et code postal",
        variant: "info",
        category: "valid",
      };
    case "CLOSED_ENTITY":
      return {
        label: "Entreprise fermée",
        detail: "Établissement ou unité légale cessé(e)",
        variant: "danger",
        category: "closed",
      };
    case "[NON-DIFFUSIBLE]":
      return {
        label: "Non-diffusible",
        detail: "Protection INSEE — données d'origine conservées",
        variant: "purple",
        category: "review",
      };
    case "NOT_FOUND_OR_NON_DIFFUSIBLE":
      return {
        label: "Introuvable ou non-diffusible",
        detail: "Absent de la base publique SIRENE — à vérifier",
        variant: "warning",
        category: "review",
      };
    case "APPROXIMATE_SIRET":
      return {
        label: "SIRET Excel tronqué",
        detail: "Notation scientifique détectée",
        variant: "warning",
        category: "review",
      };
    case "INVALID_SIREN":
      return {
        label: "À vérifier",
        detail: "SIREN invalide (contrôle Luhn)",
        variant: "warning",
        category: "review",
      };
    case "INVALID_SIRET":
      return {
        label: "À vérifier",
        detail: "SIRET invalide",
        variant: "warning",
        category: "review",
      };
    case "MISSING_SIREN":
      return {
        label: "À vérifier",
        detail: "SIREN manquant",
        variant: "warning",
        category: "review",
      };
    case "UNRESOLVED":
      return {
        label: "À vérifier",
        detail: "Aucune correspondance fiable trouvée",
        variant: "warning",
        category: "review",
      };
    case "DINUM_UNAVAILABLE":
      return {
        label: "À vérifier",
        detail: "Vérification SIRENE temporairement indisponible",
        variant: "warning",
        category: "review",
      };
    case "SIREN_SIRET_MISMATCH":
      return {
        label: "À vérifier",
        detail: "Incohérence entre le SIREN et le SIRET fournis",
        variant: "warning",
        category: "review",
      };
    case "AMBIGUOUS_MATCH":
      return {
        label: "À vérifier",
        detail: "Plusieurs entreprises proches trouvées — arbitrage manuel requis",
        variant: "warning",
        category: "review",
      };
    case "ESTABLISHMENT_CLOSED":
      return {
        label: "À vérifier",
        detail: "Établissement (SIRET) fermé alors que le siège reste actif",
        variant: "warning",
        category: "review",
      };
    case "ESTABLISHMENT_NOT_FOUND":
      return {
        label: "À vérifier",
        detail: "Établissement (SIRET) introuvable pour ce SIREN dans SIRENE",
        variant: "warning",
        category: "review",
      };
    case "PENDING_DINUM":
    default:
      return {
        label: "À vérifier",
        detail: "En attente de vérification SIRENE",
        variant: "default",
        category: "review",
      };
  }
}

export function getJobStatusLabel(status: JobStatus, totalRows?: number): string {
  switch (status) {
    case "PENDING":
      return "Préparation du fichier…";
    case "RUNNING":
      return "Vérification SIRENE & TVA en cours…";
    case "PARTIAL_FREE":
      if (typeof totalRows === "number" && totalRows <= 100) {
        return `Analyse terminée (${totalRows} ligne${totalRows > 1 ? "s" : ""})`;
      }
      return "Aperçu gratuit prêt (100 premières lignes enrichies)";
    case "COMPLETED":
      if (typeof totalRows === "number") {
        return `Analyse complète terminée (${totalRows.toLocaleString("fr-FR")} ligne${totalRows > 1 ? "s" : ""})`;
      }
      return "Analyse complète terminée";
    case "FAILED":
      return "Le traitement a rencontré une erreur";
  }
}

export function getPaStatusPresentation(
  paStatus: string | null | undefined,
  paRoutingId: string | null | undefined
): { label: string; variant: NonNullable<BadgeProps["variant"]>; routingId?: string } {
  if (!paStatus) {
    return { label: "Non vérifié", variant: "default" };
  }
  if (paStatus === "UNKNOWN_ANNUAIRE") {
    return { label: "Absent de l'Annuaire", variant: "warning" };
  }
  return {
    label: paStatus,
    variant: "success",
    routingId: paRoutingId || undefined,
  };
}
