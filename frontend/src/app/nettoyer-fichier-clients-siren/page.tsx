import type { Metadata } from "next";

import { SeoLandingPage } from "@/components/seo/SeoLandingPage";
import { buildPageMetadata } from "@/lib/seo";

const PAGE_PATH = "/nettoyer-fichier-clients-siren";
const PAGE_TITLE =
  "Nettoyer un fichier clients SIREN & SIRET pour la facturation électronique 2027";
const PAGE_DESCRIPTION =
  "Vérifiez vos SIREN et SIRET en masse via la base officielle INSEE / SIRENE. Réparez les bugs Excel (4,43E+13, zéros perdus), détectez les sociétés fermées et contrôlez la TVA. Gratuit jusqu'à 100 clients, sans inscription.";

export const metadata: Metadata = buildPageMetadata({
  title: PAGE_TITLE,
  description: PAGE_DESCRIPTION,
  path: PAGE_PATH,
  keywords: [
    "nettoyer fichier clients facturation électronique 2027",
    "vérifier SIREN en masse Excel",
    "fiabiliser base clients SIRENE",
    "réparer SIRET notation scientifique Excel",
    "vérifier TVA intracommunautaire en masse",
    "nettoyage fichier tiers B2B",
  ],
});

const FAQ_ITEMS = [
  {
    question:
      "Excel a transformé mes SIRET en « 4,43E+13 » ou supprimé le premier zéro. TiersCheck peut-il les réparer ?",
    answer:
      "Oui. TiersCheck détecte automatiquement les SIRET convertis en notation scientifique (ex. 4,43E+13), les zéros initiaux supprimés par Excel et les problèmes d'encodage CP1252 (accents cassés). Lorsqu'un identifiant est tronqué, il est signalé explicitement et rapproché des données officielles INSEE / SIRENE sans écraser votre valeur d'origine.",
  },
  {
    question:
      "Combien de clients puis-je vérifier gratuitement et faut-il créer un compte ?",
    answer:
      "Le nettoyage complet et l'export (CSV, Excel et lots Chorus Pro) sont 100 % gratuits jusqu'à 100 clients, sans création de compte ni carte bancaire. Au-delà de 100 lignes, vous voyez déjà le diagnostic local sur 100 % de votre fichier et les 100 premières vérifications SIRENE avant de décider de débloquer le fichier complet.",
  },
  {
    question:
      "Comment sont traitées les entreprises en statut « Non-Diffusible » dans SIRENE ?",
    answer:
      "Lorsqu'une entreprise est partiellement ou totalement non-diffusible (statut_diffusion N ou P dans la base INSEE), TiersCheck ne remplace jamais votre adresse ni sa raison sociale par des mentions « [NON-DIFFUSIBLE] » ou « [PROTÉGÉ] ». Vos données saisies sont préservées et une alerte claire vous invite à une vérification directe auprès du client.",
  },
  {
    question:
      "Que deviennent mes fichiers clients après le nettoyage ?",
    answer:
      "Vos fichiers sont hébergés exclusivement en France (Paris, Scaleway) et supprimés automatiquement au bout de 24 heures. Vous pouvez également déclencher une purge immédiate en 1 clic dès que vous avez téléchargé votre fichier propre. Aucune donnée n'est revendue ni utilisée pour entraîner un modèle d'IA.",
  },
];

const HOW_TO_STEPS = [
  {
    name: "Importez votre export Excel ou CSV",
    text: "Déposez votre fichier clients (.xlsx, .xls ou .csv, jusqu'à 25 Mo). TiersCheck détecte automatiquement le séparateur, l'encodage (UTF-8, Windows-1252) et les colonnes SIREN, SIRET, TVA et raison sociale.",
  },
  {
    name: "Laissez le moteur réparer les anomalies Excel",
    text: "Les zéros initiaux supprimés, espaces parasites et notations scientifiques (4,43E+13) sont détectés. Chaque identifiant passe les contrôles mathématiques Luhn, La Poste et la clé théorique de TVA française.",
  },
  {
    name: "Vérifiez le statut officiel INSEE / SIRENE",
    text: "TiersCheck interroge la base officielle SIRENE pour repérer les établissements fermés, les sociétés radiées, les changements de siège et protéger les entreprises Non-Diffusibles.",
  },
  {
    name: "Téléchargez votre base clients fiabilisée",
    text: "Exportez un fichier CSV ou Excel prêt pour votre logiciel de facturation ou votre Plateforme Agréée (PA), accompagné des lots .txt prêts pour l'Annuaire PPF Chorus Pro, puis purgez vos données en 1 clic.",
  },
];

export default function NettoyerFichierClientsSirenPage() {
  return (
    <SeoLandingPage
      path={PAGE_PATH}
      breadcrumbLabel="Nettoyer un fichier clients SIREN"
      eyebrow="Préparation 2027 · Base INSEE / SIRENE officielle"
      h1="Nettoyez votre fichier clients SIREN & SIRET avant la facturation électronique 2027"
      lead="Un seul SIREN faux ou une société fermée suffit à bloquer vos factures dès l'entrée en vigueur de la réforme. Vérifiez toute votre base Excel en masse, réparez les erreurs de format et détectez les établissements radiés en quelques minutes."
      softwareName="TiersCheck — Nettoyage de fichier clients SIREN / SIRET"
      softwareDescription={PAGE_DESCRIPTION}
      softwareFeatures={[
        "Réparation automatique des zéros perdus et notations scientifiques Excel (4,43E+13)",
        "Contrôle mathématique Luhn, La Poste et TVA intracommunautaire française",
        "Vérification en masse du statut officiel INSEE / SIRENE (entreprises actives ou fermées)",
        "Protection stricte des entreprises Non-Diffusibles sans écrasement de données",
        "Gratuit jusqu'à 100 clients sans inscription",
      ]}
      primaryCta={{
        href: "/",
        label: "Nettoyer mon fichier gratuitement (≤ 100 clients)",
      }}
      problemSectionTitle="Pourquoi Excel casse vos fichiers clients avant 2027"
      problemSectionSubtitle="Avant de choisir ou de brancher votre Plateforme Agréée (PA), votre fichier tiers est la première cause de rejet technique."
      problemCards={[
        {
          title: "Notations scientifiques & zéros supprimés",
          description:
            "À chaque ouverture CSV, Excel convertit les SIRET en nombres (4,43E+13) et efface les zéros initiaux, rendant l'identifiant inutilisable dans une facture électronique.",
          detail: "Ex. 007430012 -> 7430012",
        },
        {
          title: "Sociétés radiées ou établissements fermés",
          description:
            "Les bases CRM accumulent d'anciens SIREN ou des SIRET d'établissements fermés suite à un déménagement. Une facture émise sur un tiers inactif part en rejet immédiat.",
          detail: "Statut INSEE · Actif / Cessé",
        },
        {
          title: "TVA incohérente & encodages cassés",
          description:
            "Accents transformés (Windows-1252 / UTF-8), séparateurs mélangés et clés TVA FR erronées provoquent des contrôles manuels interminables pour vos équipes comptables.",
          detail: "Clé TVA FR + Luhn + La Poste",
        },
      ]}
      differentiatorSubtitle="Contrairement aux vérifications unitaires à la main ou aux scripts génériques qui écrasent vos données, TiersCheck est pensé spécifiquement pour la réforme française 2026–2027."
      differentiators={[
        {
          title: "Réparation automatique des bugs Excel",
          description:
            "Détection native des zéros perdus, notations scientifiques 4,43E+13, BOM UTF-8 et encodages Windows-1252 sans retraitement préalable.",
        },
        {
          title: "Détection officielle INSEE / SIRENE",
          description:
            "Contrôle direct de l'activité administrative de chaque société et signalement des établissements fermés avec conservation de vos données d'origine.",
        },
        {
          title: "Protection des Non-Diffusibles",
          description:
            "Aucune adresse ni raison sociale existante n'est écrasée par un texte « [NON-DIFFUSIBLE] » : vos informations métier restent intactes.",
        },
        {
          title: "TVA théorique française & règle La Poste",
          description:
            "Calcul automatique de la clé TVA FR attendue à partir du SIREN, contrôle Luhn standard et gestion du cas particulier La Poste (modulo 5).",
        },
        {
          title: "100 % gratuit jusqu'à 100 clients",
          description:
            "Testez immédiatement votre fichier sans compte ni carte bancaire, avec export complet CSV, Excel et lots Chorus Pro inclus.",
        },
        {
          title: "Hébergé à Paris & purge en 1 clic",
          description:
            "Traitement exclusivement en France (Scaleway, Paris), suppression automatique sous 24 heures et bouton de purge immédiate à la demande.",
        },
      ]}
      howToTitle="Comment vérifier une liste de SIREN en masse"
      howToDescription="Quatre étapes guidées pour obtenir une base tiers propre et exploitable par votre logiciel de facturation."
      howToSteps={HOW_TO_STEPS}
      faqItems={FAQ_ITEMS}
      relatedGuides={[
        {
          href: "/annuaire-ppf-chorus-pro",
          title: "Consulter l'Annuaire PPF en masse",
          description:
            "Générez vos fichiers .txt < 900 Ko compatibles Chorus Pro et réconciliez les résultats sans RECHERCHEV.",
        },
        {
          href: "/audit-mentions-obligatoires-facture-2027",
          title: "Les 4 nouvelles mentions facture 2027",
          description:
            "Auditez vos PDF natifs ou scannés selon le décret 2022-1299 et évitez l'amende de 50 € par facture.",
        },
        {
          href: "/validateur-factur-x-gratuit",
          title: "Valider un Factur-X 1.10 gratuitement",
          description:
            "Contrôle PDF/A-3, XML CII XSD et règles EN 16931 / BR-FR-CTC traduites en français.",
        },
      ]}
      bottomCtaTitle="Prêt à fiabiliser votre base clients ?"
      bottomCtaDescription="Déposez votre export Excel ou CSV et obtenez un diagnostic complet en quelques minutes. Gratuit jusqu'à 100 clients, sans inscription ni engagement."
    />
  );
}
