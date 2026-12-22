import type { Metadata } from "next";

import { SeoLandingPage } from "@/components/seo/SeoLandingPage";
import { buildPageMetadata } from "@/lib/seo";

const PAGE_PATH = "/audit-mentions-obligatoires-facture-2027";
const PAGE_TITLE =
  "Audit des 4 nouvelles mentions obligatoires facture 2027 (Décret 2022-1299)";
const PAGE_DESCRIPTION =
  "Vérifiez gratuitement la conformité de vos factures PDF (natives ou scannées) : SIREN client, adresse de livraison, nature de l'opération et option TVA d'après les débits. Score /100, exemple sans upload et rapport marque blanche.";

export const metadata: Metadata = buildPageMetadata({
  title: PAGE_TITLE,
  description: PAGE_DESCRIPTION,
  path: PAGE_PATH,
  keywords: [
    "4 nouvelles mentions obligatoires facture 2027",
    "vérifier conformité facture PDF 2027",
    "audit facture électronique 2027 gratuit",
    "amende 50 euros facturation électronique",
    "décret 2022-1299 mentions facture",
    "article 242 nonies A CGI",
  ],
});

const FAQ_ITEMS = [
  {
    question:
      "Quelles sont les 4 nouvelles mentions obligatoires sur une facture B2B en 2026–2027 ?",
    answer:
      "En application de l'article 242 nonies A du CGI et du décret 2022-1299, 4 mentions s'ajoutent aux règles existantes : (1) le numéro SIREN à 9 chiffres du client, (2) l'adresse de livraison des biens si elle diffère de l'adresse de facturation, (3) la nature de l'opération (livraison de biens, prestation de services ou opérations mixtes), et (4) la mention « Option pour le paiement de la TVA d'après les débits » uniquement lorsque le vendeur a exercé cette option.",
  },
  {
    question:
      "Quelle est l'amende prévue en cas de non-respect de la facturation électronique ?",
    answer:
      "Selon la loi de finances pour 2026, émettre une facture hors du circuit électronique obligatoire expose l'entreprise à une amende de 50 € par facture non conforme, plafonnée à 15 000 € par année civile.",
  },
  {
    question:
      "L'absence de la mention « TVA d'après les débits » rend-elle ma facture non conforme ?",
    answer:
      "Non. Cette mention est obligatoire uniquement si vous avez opté pour le paiement de la TVA d'après les débits. TiersCheck ne la classe donc jamais en erreur rouge par simple absence : il affiche une alerte orange de vérification lorsque des prestations de services ou des opérations mixtes sont détectées.",
  },
  {
    question:
      "Mes factures PDF sont-elles conservées ou utilisées pour entraîner une IA ?",
    answer:
      "Non. L'analyse fonctionne sur les PDF natifs et les documents scannés via un traitement hébergé en UE avec rétention zéro pour l'entraînement. Les fichiers sont supprimés automatiquement au bout de 24 heures (ou en 1 clic).",
  },
];

const HOW_TO_STEPS = [
  {
    name: "Déposez un modèle de facture PDF (ou testez l'exemple)",
    text: "Importez un PDF généré par votre logiciel ou un document scanné. Vous pouvez aussi explorer un exemple interactif complet sans déposer de fichier.",
  },
  {
    name: "Contrôle des 4 nouvelles mentions 2027 et des mentions B2B",
    text: "TiersCheck inspecte le SIREN client (avec clé de Luhn), l'adresse de livraison distincte, la nature de l'opération, l'option TVA d'après les débits et les mentions du Code de commerce.",
  },
  {
    name: "Consultez votre score de préparation sur 100",
    text: "Chaque point de contrôle est classé (conforme, à vérifier, manquant) avec la référence légale exacte et une action corrective concrète pour votre modèle.",
  },
  {
    name: "Exportez un rapport PDF (marque blanche pour les cabinets)",
    text: "Téléchargez un rapport d'audit prêt à transmettre à votre équipe ou à votre client final, personnalisable avec le logo du cabinet dans l'offre Pack Cabinet.",
  },
];

export default function AuditMentionsObligatoiresFacture2027Page() {
  return (
    <SeoLandingPage
      path={PAGE_PATH}
      breadcrumbLabel="Audit mentions facture 2027"
      eyebrow="CGI Art. 242 nonies A · Décret 2022-1299"
      h1="Auditez les 4 nouvelles mentions obligatoires de vos factures PDF avant 2027"
      lead="Évitez l'amende de 50 € par facture (plafonnée à 15 000 € / an). Contrôlez instantanément vos modèles PDF — natifs ou scannés — et obtenez un score de conformité sur 100 avec les références légales exactes."
      softwareName="TiersCheck — Audit des mentions obligatoires facture 2027"
      softwareDescription={PAGE_DESCRIPTION}
      softwareFeatures={[
        "Contrôle des 4 nouvelles mentions du décret 2022-1299 (Art. 242 nonies A CGI)",
        "Lecture des PDF natifs et des factures scannées",
        "Traitement IA sans rétention ni réentraînement",
        "Score de conformité sur 100 avec alerte nuancée sur la TVA d'après les débits",
        "Export de rapport PDF en marque blanche pour les cabinets d'expertise comptable",
      ]}
      primaryCta={{
        href: "/audit-facture",
        label: "Auditer ma facture PDF gratuitement",
      }}
      secondaryCta={{
        href: "/audit-facture/exemple",
        label: "Voir un exemple d'audit",
      }}
      problemSectionTitle="Les écarts qui exposent vos factures aux rejets et sanctions"
      problemSectionSubtitle="La réforme s'applique déjà en réception depuis le 1er septembre 2026 et s'étend en émission à toutes les PME et TPE au 1er septembre 2027."
      problemCards={[
        {
          title: "SIREN client absent ou invalide",
          description:
            "De nombreux modèles actuels n'affichent pas le SIREN à 9 chiffres du client B2B ou comportent une erreur de saisie impossible à détecter à l'œil nu.",
          detail: "Obligatoire · Clé Luhn",
        },
        {
          title: "Nature de l'opération & livraison",
          description:
            "L'absence de distinction entre livraison de biens, prestation de services ou opérations mixtes (et l'adresse de livraison si différente) bloque le pré-remplissage fiscal.",
          detail: "Art. 242 nonies A CGI",
        },
        {
          title: "Amende de 50 € par facture",
          description:
            "La loi de finances pour 2026 sanctionne toute facture émise hors du circuit électronique obligatoire : 50 € par document, jusqu'à 15 000 € par année civile.",
          detail: "Plafond : 15 000 € / an",
        },
      ]}
      differentiatorSubtitle="Pensé pour les dirigeants de TPE/PME et les experts-comptables qui veulent un diagnostic clair, actionnable et immédiatement partageable."
      differentiators={[
        {
          title: "PDF natifs et documents scannés",
          description:
            "Même une facture issue d'un ancien logiciel ou numérisée est analysée automatiquement grâce à une extraction documentaire adaptée au français.",
        },
        {
          title: "Vigilance nuancée sur la TVA sur les débits",
          description:
            "Pas de faux positif rouge : si la mention est absente sur une prestation de services, TiersCheck affiche une alerte orange de vérification métier.",
        },
        {
          title: "Score /100 & exemple interactif sans upload",
          description:
            "Visualisez instantanément ce que couvre l'audit grâce au spécimen en ligne avant même de déposer votre propre facture PDF.",
        },
        {
          title: "Rapports PDF en marque blanche",
          description:
            "Les cabinets d'expertise comptable génèrent des rapports prêts à envoyer à chaque client avec leur propre logo, hébergés en UE avec purge 24h.",
        },
      ]}
      howToTitle="Comment vérifier la conformité d'une facture PDF en 2 minutes"
      howToDescription="Un contrôle structuré autour des textes français en vigueur, sans configuration technique."
      howToSteps={HOW_TO_STEPS}
      faqItems={FAQ_ITEMS}
      relatedGuides={[
        {
          href: "/nettoyer-fichier-clients-siren",
          title: "Nettoyer un fichier clients SIREN",
          description:
            "Fiabilisez vos bases Excel et détectez les sociétés fermées via la base officielle INSEE / SIRENE.",
        },
        {
          href: "/validateur-factur-x-gratuit",
          title: "Validateur Factur-X 1.10 gratuit",
          description:
            "Vérifiez votre PDF/A-3 et les règles XML CII EN 16931 / BR-FR-CTC avant l'envoi à votre PA.",
        },
        {
          href: "/annuaire-ppf-chorus-pro",
          title: "Lots Annuaire PPF Chorus Pro",
          description:
            "Préparez vos fichiers .txt < 900 Ko et réconciliez les résultats Chorus Pro sans RECHERCHEV.",
        },
      ]}
      bottomCtaTitle="Testez votre modèle de facture dès maintenant"
      bottomCtaDescription="Votre premier audit PDF 2027 est gratuit. Vous pouvez également consulter un exemple complet de rapport sans déposer aucun fichier."
    />
  );
}
