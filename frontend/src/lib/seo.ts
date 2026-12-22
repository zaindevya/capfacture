import type { Metadata } from "next";

export const SITE_URL = (
  process.env.NEXT_PUBLIC_SITE_URL ?? "https://tierscheck.fr"
).replace(/\/+$/, "");

export const SITE_NAME = "TiersCheck";

export interface PageMetadataInput {
  title: string;
  description: string;
  path: string;
  keywords: string[];
}

export interface SeoFaqItem {
  question: string;
  answer: string;
}

export interface SeoHowToStep {
  name: string;
  text: string;
}

export interface SeoBreadcrumbItem {
  name: string;
  path: string;
}

export interface SoftwareApplicationJsonLdInput {
  name: string;
  description: string;
  path: string;
  featureList: string[];
}

export interface HowToJsonLdInput {
  name: string;
  description: string;
  steps: SeoHowToStep[];
}

/**
 * Construit une URL canonique absolue à partir d'un chemin relatif.
 */
export function buildCanonicalUrl(path: string): string {
  const normalized = path.trim();
  if (!normalized || normalized === "/") {
    return `${SITE_URL}/`;
  }
  const withLeadingSlash = normalized.startsWith("/") ? normalized : `/${normalized}`;
  return `${SITE_URL}${withLeadingSlash.replace(/\/+$/, "")}`;
}

/**
 * Génère les métadonnées Next.js (canonique, Open Graph, Twitter, robots) en français.
 */
export function buildPageMetadata({
  title,
  description,
  path,
  keywords,
}: PageMetadataInput): Metadata {
  const canonical = buildCanonicalUrl(path);
  const fullTitle = `${title} — ${SITE_NAME}`;

  return {
    title,
    description,
    keywords,
    alternates: {
      canonical,
    },
    openGraph: {
      title: fullTitle,
      description,
      url: canonical,
      siteName: SITE_NAME,
      locale: "fr_FR",
      type: "website",
    },
    twitter: {
      card: "summary_large_image",
      title: fullTitle,
      description,
    },
    robots: {
      index: true,
      follow: true,
    },
  };
}

/**
 * JSON-LD SoftwareApplication pour les pages outils / guides TiersCheck.
 */
export function buildSoftwareApplicationJsonLd({
  name,
  description,
  path,
  featureList,
}: SoftwareApplicationJsonLdInput): Record<string, unknown> {
  return {
    "@context": "https://schema.org",
    "@type": "SoftwareApplication",
    name,
    description,
    url: buildCanonicalUrl(path),
    applicationCategory: "BusinessApplication",
    operatingSystem: "Web",
    inLanguage: "fr-FR",
    offers: {
      "@type": "Offer",
      price: "0",
      priceCurrency: "EUR",
    },
    featureList,
  };
}

/**
 * JSON-LD FAQPage strictement aligné sur la FAQ affichée.
 */
export function buildFaqPageJsonLd(items: SeoFaqItem[]): Record<string, unknown> {
  return {
    "@context": "https://schema.org",
    "@type": "FAQPage",
    mainEntity: items.map((item) => ({
      "@type": "Question",
      name: item.question,
      acceptedAnswer: {
        "@type": "Answer",
        text: item.answer,
      },
    })),
  };
}

/**
 * JSON-LD HowTo avec étapes numérotées à partir de 1.
 */
export function buildHowToJsonLd({
  name,
  description,
  steps,
}: HowToJsonLdInput): Record<string, unknown> {
  return {
    "@context": "https://schema.org",
    "@type": "HowTo",
    name,
    description,
    step: steps.map((step, index) => ({
      "@type": "HowToStep",
      position: index + 1,
      name: step.name,
      text: step.text,
    })),
  };
}

/**
 * JSON-LD BreadcrumbList avec positions numérotées à partir de 1.
 */
export function buildBreadcrumbJsonLd(
  items: SeoBreadcrumbItem[]
): Record<string, unknown> {
  return {
    "@context": "https://schema.org",
    "@type": "BreadcrumbList",
    itemListElement: items.map((item, index) => ({
      "@type": "ListItem",
      position: index + 1,
      name: item.name,
      item: buildCanonicalUrl(item.path),
    })),
  };
}
