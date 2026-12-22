import Link from "next/link";
import {
  ArrowRight,
  CheckCircle2,
  ChevronRight,
  Clock,
  Lock,
  Server,
  ShieldCheck,
  Sparkles,
} from "lucide-react";

import { SeoFaqAccordion } from "@/components/seo/SeoFaqAccordion";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import {
  buildBreadcrumbJsonLd,
  buildFaqPageJsonLd,
  buildHowToJsonLd,
  buildSoftwareApplicationJsonLd,
  type SeoFaqItem,
  type SeoHowToStep,
} from "@/lib/seo";

export interface SeoCta {
  label: string;
  href: string;
}

export interface SeoProblemCard {
  title: string;
  description: string;
  detail?: string;
}

export interface SeoDifferentiatorItem {
  title: string;
  description: string;
}

export interface SeoRelatedGuide {
  href: string;
  title: string;
  description: string;
}

export interface SeoLandingPageProps {
  path: string;
  breadcrumbLabel: string;
  eyebrow: string;
  h1: string;
  lead: string;
  softwareName: string;
  softwareDescription: string;
  softwareFeatures: string[];
  primaryCta: SeoCta;
  secondaryCta?: SeoCta;
  trustBadges?: string[];
  problemSectionTitle: string;
  problemSectionSubtitle: string;
  problemCards: SeoProblemCard[];
  differentiatorTitle?: string;
  differentiatorSubtitle: string;
  differentiators: SeoDifferentiatorItem[];
  howToTitle: string;
  howToDescription: string;
  howToSteps: SeoHowToStep[];
  faqTitle?: string;
  faqSubtitle?: string;
  faqItems: SeoFaqItem[];
  relatedGuides: SeoRelatedGuide[];
  bottomCtaTitle: string;
  bottomCtaDescription: string;
}

function JsonLdScript({ data }: { data: Record<string, unknown> }) {
  return (
    <script
      type="application/ld+json"
      dangerouslySetInnerHTML={{
        __html: JSON.stringify(data).replace(/</g, "\\u003c"),
      }}
    />
  );
}

const DEFAULT_TRUST_BADGES = [
  "Hébergé en France (Paris · Scaleway)",
  "Purge auto 24h & suppression 1 clic",
  "Sans inscription pour tester",
];

export function SeoLandingPage({
  path,
  breadcrumbLabel,
  eyebrow,
  h1,
  lead,
  softwareName,
  softwareDescription,
  softwareFeatures,
  primaryCta,
  secondaryCta,
  trustBadges = DEFAULT_TRUST_BADGES,
  problemSectionTitle,
  problemSectionSubtitle,
  problemCards,
  differentiatorTitle = "Ce qui distingue TiersCheck",
  differentiatorSubtitle,
  differentiators,
  howToTitle,
  howToDescription,
  howToSteps,
  faqTitle,
  faqSubtitle,
  faqItems,
  relatedGuides,
  bottomCtaTitle,
  bottomCtaDescription,
}: SeoLandingPageProps) {
  const breadcrumbJsonLd = buildBreadcrumbJsonLd([
    { name: "Accueil", path: "/" },
    { name: breadcrumbLabel, path },
  ]);
  const softwareJsonLd = buildSoftwareApplicationJsonLd({
    name: softwareName,
    description: softwareDescription,
    path,
    featureList: softwareFeatures,
  });
  const howToJsonLd = buildHowToJsonLd({
    name: howToTitle,
    description: howToDescription,
    steps: howToSteps,
  });
  const faqJsonLd = buildFaqPageJsonLd(faqItems);

  return (
    <div className="pb-16">
      <JsonLdScript data={breadcrumbJsonLd} />
      <JsonLdScript data={softwareJsonLd} />
      <JsonLdScript data={howToJsonLd} />
      <JsonLdScript data={faqJsonLd} />

      {/* Hero */}
      <section className="hero-surface border-b border-slate-200/70 px-4 pb-12 pt-6 sm:px-6 sm:pb-16 sm:pt-8">
        <div className="mx-auto max-w-5xl">
          <nav aria-label="Fil d'Ariane" className="mb-6">
            <ol className="flex flex-wrap items-center gap-1.5 text-xs text-slate-600">
              <li>
                <Link href="/" className="hover:text-slate-900 hover:underline">
                  Accueil
                </Link>
              </li>
              <li aria-hidden="true">
                <ChevronRight className="h-3.5 w-3.5 text-slate-400" />
              </li>
              <li aria-current="page" className="font-medium text-slate-900">
                {breadcrumbLabel}
              </li>
            </ol>
          </nav>

          <div className="mx-auto max-w-3xl text-center">
            <Badge
              variant="info"
              className="gap-1.5 border-blue-200 bg-blue-50 px-3.5 py-1 text-xs font-semibold text-blue-800"
            >
              <Sparkles className="h-3.5 w-3.5" aria-hidden="true" />
              {eyebrow}
            </Badge>

            <h1 className="mt-4 text-3xl font-extrabold tracking-tight text-slate-900 sm:text-4xl lg:text-[2.6rem] lg:leading-[1.15]">
              {h1}
            </h1>

            <p className="mt-4 text-base leading-relaxed text-slate-600 sm:text-lg">
              {lead}
            </p>

            <div className="mt-7 flex flex-col items-center justify-center gap-3 sm:flex-row">
              <Button asChild variant="primary" size="lg" className="w-full sm:w-auto">
                <Link href={primaryCta.href}>
                  {primaryCta.label}
                  <ArrowRight className="h-4 w-4" aria-hidden="true" />
                </Link>
              </Button>
              {secondaryCta && (
                <Button asChild variant="outline" size="lg" className="w-full sm:w-auto">
                  <Link href={secondaryCta.href}>{secondaryCta.label}</Link>
                </Button>
              )}
            </div>

            <div className="mt-6 flex flex-wrap items-center justify-center gap-x-5 gap-y-2 text-xs font-medium text-slate-600">
              {trustBadges.map((badge, index) => {
                const Icon =
                  index === 0 ? Server : index === 1 ? Clock : ShieldCheck;
                return (
                  <span key={badge} className="inline-flex items-center gap-1.5">
                    <Icon className="h-3.5 w-3.5 text-emerald-700" aria-hidden="true" />
                    {badge}
                  </span>
                );
              })}
            </div>
          </div>
        </div>
      </section>

      <div className="mx-auto max-w-5xl space-y-16 px-4 pt-12 sm:px-6 sm:pt-16">
        {/* Problem / Context */}
        <section aria-label={problemSectionTitle}>
          <div className="mx-auto max-w-2xl text-center">
            <h2 className="text-2xl font-bold tracking-tight text-slate-900 sm:text-3xl">
              {problemSectionTitle}
            </h2>
            <p className="mt-2 text-sm leading-relaxed text-slate-600 sm:text-base">
              {problemSectionSubtitle}
            </p>
          </div>

          <div className="mt-8 grid gap-4 md:grid-cols-3">
            {problemCards.map((card) => (
              <Card key={card.title} className="flex flex-col justify-between bg-white">
                <CardHeader className="pb-2">
                  <CardTitle className="text-base font-semibold text-slate-900">
                    {card.title}
                  </CardTitle>
                </CardHeader>
                <CardContent className="flex flex-1 flex-col justify-between gap-3 text-sm leading-relaxed text-slate-600">
                  <p>{card.description}</p>
                  {card.detail && (
                    <span className="inline-block w-fit rounded-md bg-slate-100 px-2 py-0.5 font-mono text-[11px] text-slate-700">
                      {card.detail}
                    </span>
                  )}
                </CardContent>
              </Card>
            ))}
          </div>
        </section>

        {/* Differentiators Callout */}
        <section
          aria-label={differentiatorTitle}
          className="rounded-2xl border border-blue-200 bg-gradient-to-br from-blue-50/70 via-white to-slate-50 p-6 shadow-xs sm:p-8"
        >
          <div className="max-w-2xl">
            <Badge variant="info" className="mb-3">
              Avantage produit
            </Badge>
            <h2 className="text-2xl font-bold tracking-tight text-slate-900 sm:text-3xl">
              {differentiatorTitle}
            </h2>
            <p className="mt-2 text-sm leading-relaxed text-slate-600 sm:text-base">
              {differentiatorSubtitle}
            </p>
          </div>

          <ul className="mt-6 grid gap-4 sm:grid-cols-2">
            {differentiators.map((item) => (
              <li
                key={item.title}
                className="flex items-start gap-3 rounded-xl border border-slate-200/80 bg-white/90 p-4"
              >
                <CheckCircle2
                  className="mt-0.5 h-5 w-5 shrink-0 text-emerald-700"
                  aria-hidden="true"
                />
                <div className="space-y-1">
                  <p className="text-sm font-semibold text-slate-900">{item.title}</p>
                  <p className="text-xs leading-relaxed text-slate-600">
                    {item.description}
                  </p>
                </div>
              </li>
            ))}
          </ul>
        </section>

        {/* How-To Steps */}
        <section aria-label={howToTitle}>
          <div className="mx-auto max-w-2xl text-center">
            <h2 className="text-2xl font-bold tracking-tight text-slate-900 sm:text-3xl">
              {howToTitle}
            </h2>
            <p className="mt-2 text-sm leading-relaxed text-slate-600 sm:text-base">
              {howToDescription}
            </p>
          </div>

          <ol className="mt-8 grid gap-4 md:grid-cols-2">
            {howToSteps.map((step, index) => (
              <li
                key={step.name}
                className="flex items-start gap-4 rounded-xl border border-slate-200 bg-white p-5 shadow-xs"
              >
                <span className="tabular-nums flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-slate-900 text-sm font-bold text-white">
                  {index + 1}
                </span>
                <div>
                  <h3 className="text-sm font-semibold text-slate-900">{step.name}</h3>
                  <p className="mt-1 text-sm leading-relaxed text-slate-600">
                    {step.text}
                  </p>
                </div>
              </li>
            ))}
          </ol>
        </section>

        {/* FAQ */}
        <SeoFaqAccordion
          items={faqItems}
          title={faqTitle}
          subtitle={faqSubtitle}
        />

        {/* Related Guides */}
        <section aria-label="Autres guides de préparation 2027">
          <div className="mb-5 text-center">
            <h2 className="text-xl font-bold tracking-tight text-slate-900">
              Poursuivre votre préparation 2027
            </h2>
          </div>
          <div className="grid gap-4 md:grid-cols-3">
            {relatedGuides.map((guide) => (
              <Link
                key={guide.href}
                href={guide.href}
                className="group flex flex-col justify-between rounded-xl border border-slate-200 bg-white p-5 transition-colors hover:border-blue-300 hover:bg-blue-50/30"
              >
                <div>
                  <h3 className="text-sm font-semibold text-slate-900 group-hover:text-blue-800">
                    {guide.title}
                  </h3>
                  <p className="mt-1.5 text-xs leading-relaxed text-slate-600">
                    {guide.description}
                  </p>
                </div>
                <span className="mt-3 inline-flex items-center gap-1 text-xs font-semibold text-blue-700">
                  Lire le guide
                  <ArrowRight
                    className="h-3.5 w-3.5 transition-transform group-hover:translate-x-0.5"
                    aria-hidden="true"
                  />
                </span>
              </Link>
            ))}
          </div>
        </section>

        {/* Bottom CTA */}
        <section className="rounded-2xl border border-slate-200 bg-white p-6 text-center shadow-xs sm:p-8">
          <h2 className="text-2xl font-bold tracking-tight text-slate-900">
            {bottomCtaTitle}
          </h2>
          <p className="mx-auto mt-2 max-w-2xl text-sm leading-relaxed text-slate-600">
            {bottomCtaDescription}
          </p>
          <div className="mt-6 flex flex-col items-center justify-center gap-3 sm:flex-row">
            <Button asChild variant="primary" size="lg" className="w-full sm:w-auto">
              <Link href={primaryCta.href}>
                {primaryCta.label}
                <ArrowRight className="h-4 w-4" aria-hidden="true" />
              </Link>
            </Button>
            {secondaryCta && (
              <Button asChild variant="outline" size="lg" className="w-full sm:w-auto">
                <Link href={secondaryCta.href}>{secondaryCta.label}</Link>
              </Button>
            )}
          </div>
          <p className="mx-auto mt-5 flex max-w-2xl items-center justify-center gap-1.5 text-xs leading-relaxed text-slate-500">
            <Lock className="h-3.5 w-3.5 shrink-0 text-emerald-700" aria-hidden="true" />
            <span>
              TiersCheck est une Solution Compatible de préparation pré-émission. Ce
              service n&apos;est pas une Plateforme Agréée (PA) et ne transmet aucune
              facture à la DGFiP ou au PPF.
            </span>
          </p>
        </section>
      </div>
    </div>
  );
}
