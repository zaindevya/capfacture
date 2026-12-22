import type { Metadata } from "next";

import { CsvDropzone } from "@/components/csv-dropzone";
import { HomeFaq } from "@/components/home-faq";
import { AudienceSplit } from "@/components/landing/audience-split";
import { BeforeAfterPreview } from "@/components/landing/before-after-preview";
import { ComparisonMatrix } from "@/components/landing/comparison-matrix";
import { ModuleStrip } from "@/components/landing/module-strip";
import { WorkflowSteps } from "@/components/landing/workflow-steps";

export const metadata: Metadata = {
  title: {
    absolute: "TiersCheck — Pré-contrôle facturation électronique 2027",
  },
};

export default function HomePage() {
  return (
    <div>
      {/* Hero + Dropzone + 4-Module Quick-Jump Strip */}
      <section className="hero-surface border-b border-slate-200/70 px-4 pb-12 pt-9 sm:px-6 sm:pb-14 sm:pt-12">
        <div className="mx-auto max-w-5xl">
          <div className="mx-auto max-w-3xl text-center">
            <span className="inline-flex items-center whitespace-nowrap rounded-full border border-blue-200 bg-blue-50 px-3 py-1 text-[11px] font-semibold text-blue-800 sm:px-3.5 sm:text-xs">
              Réforme 2026–2027 · Gratuit jusqu&apos;à 100&nbsp;clients
            </span>
            <h1 className="mt-4 text-3xl font-extrabold tracking-tight text-slate-900 sm:text-5xl sm:leading-[1.12]">
              Fiabilisez votre base clients avant la facturation électronique.
            </h1>
            <p className="mx-auto mt-3.5 max-w-2xl text-base leading-relaxed text-slate-600 sm:text-lg">
              Réparez vos fichiers Excel, vérifiez chaque client dans la base officielle INSEE
              (SIRENE), repérez les entreprises fermées et préparez vos exports pour votre
              Plateforme Agréée.
            </p>
          </div>

          <div id="importer-fichier" className="mx-auto mt-7 max-w-2xl scroll-mt-20">
            <CsvDropzone />
          </div>

          <ModuleStrip />
        </div>
      </section>

      <div className="mx-auto max-w-5xl px-4 pb-16 sm:px-6">
        <BeforeAfterPreview />
        <WorkflowSteps />
        <ComparisonMatrix />
        <AudienceSplit />
        <HomeFaq />
      </div>
    </div>
  );
}
