import type { Metadata } from "next";

import { SeoLandingPage } from "@/components/seo/SeoLandingPage";
import { buildPageMetadata } from "@/lib/seo";

const PAGE_PATH = "/annuaire-ppf-chorus-pro";
const PAGE_TITLE =
  "Consulter l'Annuaire PPF Chorus Pro en masse (fichiers .txt < 900 Ko & réconciliation)";
const PAGE_DESCRIPTION =
  "Préparez automatiquement vos fichiers .txt UTF-8 (≤ 5 000 SIREN et ≤ 900 Ko) acceptés par l'Annuaire public PPF sur Chorus Pro, puis réconciliez le CSV de retour avec votre base clients sans formule RECHERCHEV.";

export const metadata: Metadata = buildPageMetadata({
  title: PAGE_TITLE,
  description: PAGE_DESCRIPTION,
  path: PAGE_PATH,
  keywords: [
    "consulter annuaire PPF en masse",
    "vérifier liste SIREN annuaire facturation électronique",
    "fichier txt SIREN Chorus Pro 1 Mo",
    "vérifier plateforme agréée client SIREN",
    "réconciliation CSV annuaire PPF",
    "export SIREN Chorus Pro",
  ],
});

const FAQ_ITEMS = [
  {
    question:
      "Pourquoi Chorus Pro refuse-t-il mon fichier de SIREN lors de l'import dans l'Annuaire PPF ?",
    answer:
      "L'interface publique de l'Annuaire PPF sur facturation.chorus-pro.gouv.fr impose une limite stricte de taille (1 Mo maximum) et attend un fichier texte brut contenant uniquement des SIREN valides à 9 chiffres. TiersCheck découpe automatiquement vos SIREN uniques en lots UTF-8 de ≤ 5 000 SIREN et ≤ 900 Ko pour passer sans erreur.",
  },
  {
    question:
      "TiersCheck interroge-t-il directement l'API de l'Annuaire PPF à ma place ?",
    answer:
      "Non. L'accès API automatisé à l'Annuaire PPF est réservé aux Plateformes Agréées (PA) immatriculées par la DGFiP. En tant que Solution Compatible de préparation amont, TiersCheck automatise tout ce qui est autorisé et chronophage : nettoyage, dédoublonnage, découpage en lots conformes à Chorus Pro et réconciliation en 1 clic du CSV de résultat.",
  },
  {
    question:
      "Comment rattacher les résultats Chorus Pro à mon fichier clients sans RECHERCHEV ?",
    answer:
      "Une fois que vous avez téléchargé le fichier de résultat produit par Chorus Pro, importez-le dans votre dossier TiersCheck. L'outil associe automatiquement chaque ligne de votre base clients à la Plateforme Agréée (PA) déclarée et au statut d'adressage, sans aucune formule Excel VLOOKUP / RECHERCHEV.",
  },
  {
    question:
      "Les SIREN en double ou invalides sont-ils exclus des lots .txt ?",
    answer:
      "Oui. TiersCheck ne conserve que les SIREN valides (9 chiffres, contrôle de Luhn vérifié) et supprime les doublons afin de réduire au maximum le nombre de lots à déposer sur Chorus Pro.",
  },
];

const HOW_TO_STEPS = [
  {
    name: "Importez et nettoyez votre fichier clients",
    text: "Déposez votre export Excel ou CSV. TiersCheck extrait, corrige et valide les SIREN à 9 chiffres avant de supprimer automatiquement les doublons.",
  },
  {
    name: "Téléchargez vos lots .txt prêts pour Chorus Pro",
    text: "Récupérez en un clic un ou plusieurs fichiers .txt en UTF-8 respectant strictement la double limite de ≤ 5 000 SIREN et ≤ 900 Ko par fichier.",
  },
  {
    name: "Déposez les lots sur l'Annuaire public PPF",
    text: "Connectez-vous à facturation.chorus-pro.gouv.fr, importez chaque fichier .txt généré puis téléchargez le fichier CSV brut retourné par l'Annuaire.",
  },
  {
    name: "Réconciliez le CSV de retour en 1 clic",
    text: "Réimportez le CSV Chorus Pro dans TiersCheck : vos colonnes clients sont enrichies avec la Plateforme Agréée (PA) et les adresses électroniques connues, sans aucune formule RECHERCHEV.",
  },
];

export default function AnnuairePpfChorusProPage() {
  return (
    <SeoLandingPage
      path={PAGE_PATH}
      breadcrumbLabel="Annuaire PPF & Chorus Pro"
      eyebrow="Pont Annuaire PPF · Lots UTF-8 < 900 Ko"
      h1="Consultez l'Annuaire PPF Chorus Pro en masse sans découpage manuel ni RECHERCHEV"
      lead="L'Annuaire public du Portail Public de Facturation (PPF) refuse les fichiers au-delà de 1 Mo et renvoie un CSV brut séparé de votre base clients. TiersCheck prépare des lots .txt parfaits et réconcilie le résultat automatiquement."
      softwareName="TiersCheck — Pont Annuaire PPF Chorus Pro"
      softwareDescription={PAGE_DESCRIPTION}
      softwareFeatures={[
        "Dédoublonnage automatique des SIREN valides à 9 chiffres",
        "Découpage en lots UTF-8 .txt respectant ≤ 5 000 SIREN et ≤ 900 Ko",
        "Réconciliation en 1 clic du CSV brut retourné par Chorus Pro",
        "Suppression des formules Excel RECHERCHEV / VLOOKUP",
      ]}
      primaryCta={{
        href: "/",
        label: "Préparer mes lots Annuaire PPF",
      }}
      problemSectionTitle="Le vrai frein de l'Annuaire public PPF sur Chorus Pro"
      problemSectionSubtitle="Savoir quelle Plateforme Agréée (PA) a choisi chacun de vos clients est indispensable pour 2026–2027, mais la consultation par lot reste laborieuse."
      problemCards={[
        {
          title: "Plafond strict de 1 Mo par import",
          description:
            "Dès que votre fichier dépasse la limite de taille ou contient des caractères parasites, Chorus Pro rejette l'intégralité du dépôt sans détailler la ligne fautive.",
          detail: "Limite Chorus Pro : ≤ 1 Mo",
        },
        {
          title: "SIREN invalides & doublons inutiles",
          description:
            "Un export CRM contient souvent plusieurs établissements (SIRET) pour le même SIREN, ainsi que des espaces ou zéros manquants qui faussent la recherche dans l'Annuaire.",
          detail: "Dédoublonnage 9 chiffres",
        },
        {
          title: "Un CSV brut à recoller à la main",
          description:
            "Chorus Pro renvoie un export séparé. Sans outil dédié, vos équipes doivent croiser les tableaux avec des formules RECHERCHEV fragiles à chaque mise à jour.",
          detail: "Zéro VLOOKUP / RECHERCHEV",
        },
      ]}
      differentiatorSubtitle="TiersCheck transforme un processus manuel de plusieurs heures en une séquence simple, fiable et reproductible à chaque campagne client."
      differentiators={[
        {
          title: "Double plafond sécurisé : ≤ 5 000 SIREN & ≤ 900 Ko",
          description:
            "Chaque fichier .txt généré reste volontairement sous le seuil de 1 Mo de Chorus Pro et respecte l'encodage UTF-8 attendu pour éviter tout rejet technique.",
        },
        {
          title: "Dédoublonnage automatique des SIREN",
          description:
            "Plusieurs établissements du même groupe ? TiersCheck regroupe et ne soumet qu'une seule fois chaque SIREN valide (Luhn vérifié).",
        },
        {
          title: "Réconciliation en 1 clic sans formule",
          description:
            "Réimportez simplement le CSV de réponse Chorus Pro : TiersCheck recoupe automatiquement vos lignes clients d'origine sans RECHERCHEV.",
        },
        {
          title: "Prêt pour les cabinets d'expertise comptable",
          description:
            "Avec l'espace cabinet, préparez et suivez les lots Annuaire PPF de chaque dossier client de manière isolée et sécurisée.",
        },
      ]}
      howToTitle="Comment vérifier une liste de SIREN dans l'Annuaire PPF"
      howToDescription="De votre export ERP brut jusqu'au fichier enrichi avec les adresses de facturation électronique de vos clients."
      howToSteps={HOW_TO_STEPS}
      faqItems={FAQ_ITEMS}
      relatedGuides={[
        {
          href: "/nettoyer-fichier-clients-siren",
          title: "Nettoyer un fichier clients SIREN",
          description:
            "Réparez vos SIRET Excel (4,43E+13, zéros perdus) et contrôlez vos tiers via la base officielle INSEE / SIRENE.",
        },
        {
          href: "/audit-mentions-obligatoires-facture-2027",
          title: "Les 4 nouvelles mentions facture 2027",
          description:
            "Vérifiez vos modèles de factures PDF natifs ou scannés face au décret 2022-1299.",
        },
        {
          href: "/validateur-factur-x-gratuit",
          title: "Validateur Factur-X 1.10 gratuit",
          description:
            "Testez vos PDF/A-3 et votre XML CII EN 16931 / BR-FR-CTC avec explications claires en français.",
        },
      ]}
      bottomCtaTitle="Générez vos lots Chorus Pro prêts à importer"
      bottomCtaDescription="Déposez votre fichier clients pour nettoyer vos SIREN et télécharger immédiatement vos fichiers .txt < 900 Ko conformes à l'Annuaire public PPF."
    />
  );
}
