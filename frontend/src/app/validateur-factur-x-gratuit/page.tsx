import type { Metadata } from "next";

import { SeoLandingPage } from "@/components/seo/SeoLandingPage";
import { buildPageMetadata } from "@/lib/seo";

const PAGE_PATH = "/validateur-factur-x-gratuit";
const PAGE_TITLE =
  "Validateur Factur-X 1.10 gratuit en ligne (PDF/A-3, XML CII EN 16931 & BR-FR-CTC)";
const PAGE_DESCRIPTION =
  "Validez gratuitement vos factures Factur-X 1.10 / ZUGFeRD 2.6 en 3 étapes : conformité PDF/A-3, schéma XML CII XSD et règles Schematron EN 16931 / BR-FR-CTC traduites en français. Générateur de spécimen conforme inclus.";

export const metadata: Metadata = buildPageMetadata({
  title: PAGE_TITLE,
  description: PAGE_DESCRIPTION,
  path: PAGE_PATH,
  keywords: [
    "validateur Factur-X gratuit en ligne",
    "vérifier facture Factur-X 1.10",
    "valider XML CII EN 16931 BR-FR-CTC",
    "générer spécimen Factur-X 1.10",
    "contrôle PDF/A-3 Factur-X",
    "AFNOR XP Z12-012",
  ],
});

const FAQ_ITEMS = [
  {
    question:
      "Quelles versions et quels profils Factur-X sont contrôlés par TiersCheck ?",
    answer:
      "TiersCheck est aligné sur Factur-X 1.10 / ZUGFeRD 2.6 et le socle normatif français AFNOR XP Z12-012 v1.5. Le profil cible recommandé est EN 16931 (les profils minimaux comme BASIC WL étant uniquement tolérés de manière transitoire en France jusqu'au 1er septembre 2027).",
  },
  {
    question:
      "En quoi consiste la validation en 3 étapes ?",
    answer:
      "Étape 1 : vérification du conteneur PDF/A-3 et de la pièce jointe XML embarquée. Étape 2 : validation syntaxique du fichier XML UN/CEFACT CII par rapport au schéma XSD officiel. Étape 3 : contrôle des règles métier Schematron européennes (EN 16931) et françaises (BR-FR-CTC) avec traduction en clair en français.",
  },
  {
    question:
      "Je n'ai pas encore de fichier Factur-X : puis-je générer un exemple conforme ?",
    answer:
      "Oui. L'outil intègre un générateur de spécimen Factur-X 1.10 en 1 clic qui produit un PDF/A-3 valide accompagné de son XML CII EN 16931 conforme. Il est idéal pour tester votre logiciel, former votre équipe ou valider votre chaîne d'intégration.",
  },
  {
    question:
      "Mes fichiers XML et PDF sont-ils supprimés après validation ?",
    answer:
      "Oui. Les fichiers déposés pour validation sont traités en France (Paris, Scaleway) et supprimés automatiquement au bout de 24 heures, sans revente ni réutilisation.",
  },
];

const HOW_TO_STEPS = [
  {
    name: "Déposez votre facture Factur-X ou générez un spécimen",
    text: "Importez un fichier PDF/A-3 contenant un XML CII embarqué, ou cliquez sur le générateur pour télécharger un spécimen Factur-X 1.10 conforme.",
  },
  {
    name: "Étape 1 — Contrôle du conteneur PDF/A-3",
    text: "TiersCheck vérifie la structure PDF/A-3, la présence effective de la pièce jointe XML et la cohérence des métadonnées XMP du document.",
  },
  {
    name: "Étape 2 — Validation syntaxique XML CII (XSD)",
    text: "Le flux UN/CEFACT Cross Industry Invoice (CII) est contrôlé face aux schémas XSD officiels afin d'identifier toute balise manquante ou mal formée.",
  },
  {
    name: "Étape 3 — Règles métier EN 16931 & BR-FR-CTC en français",
    text: "Chaque erreur ou avertissement Schematron est traduit en français clair avec une piste de correction concrète pour votre ERP ou éditeur de facturation.",
  },
];

export default function ValidateurFacturXGratuitPage() {
  return (
    <SeoLandingPage
      path={PAGE_PATH}
      breadcrumbLabel="Validateur Factur-X 1.10 gratuit"
      eyebrow="Factur-X 1.10 / ZUGFeRD 2.6 · AFNOR XP Z12-012 v1.5"
      h1="Validateur Factur-X 1.10 gratuit en ligne avec erreurs traduites en français"
      lead="Ne déchiffrez plus des rapports XSD ou Schematron cryptiques. Contrôlez vos factures en 3 étapes (PDF/A-3, XML CII XSD, EN 16931 / BR-FR-CTC) ou générez en 1 clic un spécimen Factur-X 1.10 conforme."
      softwareName="TiersCheck — Validateur & générateur Factur-X 1.10"
      softwareDescription={PAGE_DESCRIPTION}
      softwareFeatures={[
        "Validation en 3 étapes : PDF/A-3, XML CII XSD et Schematron EN 16931 / BR-FR-CTC",
        "Traduction claire en français de chaque règle technique et action corrective",
        "Générateur de spécimen Factur-X 1.10 conforme en 1 clic",
        "Hébergement France (Paris) et purge automatique sous 24h",
      ]}
      primaryCta={{
        href: "/factur-x",
        label: "Valider ou générer un Factur-X 1.10",
      }}
      problemSectionTitle="Pourquoi une facture Factur-X peut être rejetée par une PA"
      problemSectionSubtitle="Un PDF qui s'affiche correctement à l'écran peut pourtant contenir un XML non conforme qui bloquera sa transmission."
      problemCards={[
        {
          title: "PDF simple sans structure PDF/A-3",
          description:
            "Attacher un XML dans un PDF classique ne suffit pas : les métadonnées XMP et la conformité PDF/A-3 doivent respecter strictement la norme Factur-X 1.10.",
          detail: "Conteneur PDF/A-3 + XMP",
        },
        {
          title: "XML CII invalide face au XSD",
          description:
            "Une balise mal ordonnée, un code unité incorrect ou un format de date non standard provoque un rejet technique immédiat avant même la lecture métier.",
          detail: "UN/CEFACT CII XSD",
        },
        {
          title: "Règles BR-FR-CTC incompréhensibles",
          description:
            "Les codes Schematron européens (EN 16931) et français (BR-FR-CTC) sont rédigés en jargon technique anglais, difficiles à corriger pour une équipe finance.",
          detail: "EN 16931 & BR-FR-CTC",
        },
      ]}
      differentiatorSubtitle="TiersCheck réunit la rigueur des moteurs normatifs officiels et une restitution lisible par tous vos interlocuteurs métier et techniques."
      differentiators={[
        {
          title: "Pipeline de validation complet en 3 niveaux",
          description:
            "Contrôle successif du conteneur PDF/A-3, du schéma XML CII (XSD) et des règles métier Schematron EN 16931 et françaises BR-FR-CTC.",
        },
        {
          title: "Règles traduites en français actionnable",
          description:
            "Fini les codes d'erreur obscurs : chaque anomalie explique clairement ce qui pose problème et comment la corriger dans votre logiciel.",
        },
        {
          title: "Générateur de spécimen Factur-X 1.10 en 1 clic",
          description:
            "Produisez instantanément un exemple conforme pour tester l'intégration de votre ERP, de votre CRM ou de votre future Plateforme Agréée (PA).",
        },
        {
          title: "Confidentialité & hébergement Paris",
          description:
            "Vos factures de test restent hébergées en France (Scaleway, Paris) et sont automatiquement purgées au bout de 24 heures.",
        },
      ]}
      howToTitle="Comment valider une facture Factur-X en ligne"
      howToDescription="Un diagnostic technique complet et compréhensible en quelques secondes."
      howToSteps={HOW_TO_STEPS}
      faqItems={FAQ_ITEMS}
      relatedGuides={[
        {
          href: "/audit-mentions-obligatoires-facture-2027",
          title: "Les 4 nouvelles mentions facture 2027",
          description:
            "Vérifiez les mentions obligatoires du décret 2022-1299 sur vos PDF natifs ou scannés.",
        },
        {
          href: "/nettoyer-fichier-clients-siren",
          title: "Nettoyer un fichier clients SIREN",
          description:
            "Fiabilisez vos exports Excel et détectez les entreprises fermées via la base officielle INSEE / SIRENE.",
        },
        {
          href: "/annuaire-ppf-chorus-pro",
          title: "Lots Annuaire PPF Chorus Pro",
          description:
            "Découpez vos SIREN en lots .txt < 900 Ko et réconciliez le retour Chorus Pro sans RECHERCHEV.",
        },
      ]}
      bottomCtaTitle="Validez vos fichiers Factur-X 1.10 dès aujourd'hui"
      bottomCtaDescription="Déposez une facture Factur-X pour obtenir un rapport clair en français ou téléchargez en 1 clic un spécimen 100 % conforme."
    />
  );
}
