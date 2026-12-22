import type { Metadata } from "next";
import Link from "next/link";
import {
  ArrowRight,
  CheckCircle2,
  FileCheck2,
  FileCode2,
  FileText,
  SearchCheck,
} from "lucide-react";

import { CsvDropzone } from "@/components/csv-dropzone";
import { HomeFaq } from "@/components/home-faq";
import { HomePreview } from "@/components/home-preview";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

export const metadata: Metadata = {
  title: {
    absolute: "TiersCheck — Pré-contrôle facturation électronique 2027",
  },
};

export default function HomePage() {
  return (
    <div>
      {/* Hero + Dropzone */}
      <section className="hero-surface border-b border-slate-200/70 px-4 pb-12 pt-10 sm:px-6 sm:pb-16 sm:pt-14">
        <div className="mx-auto max-w-5xl">
          <div className="mx-auto max-w-3xl text-center">
            <span className="inline-flex items-center gap-1.5 rounded-full border border-blue-200 bg-blue-50 px-3.5 py-1 text-xs font-semibold text-blue-800">
              Réforme e-invoicing 2026–2027 · Gratuit jusqu&apos;à 100 clients · Sans compte
            </span>
            <h1 className="mt-4 text-3xl font-extrabold tracking-tight text-slate-900 sm:text-5xl sm:leading-[1.12]">
              Fiabilisez votre base clients avant la facturation électronique.
            </h1>
            <p className="mx-auto mt-4 max-w-2xl text-base leading-relaxed text-slate-600 sm:text-lg">
              Réparez vos fichiers Excel, vérifiez chaque client dans la base officielle INSEE
              (SIRENE), repérez les entreprises fermées et préparez vos exports pour votre
              Plateforme Agréée.
            </p>
          </div>

          <div className="mx-auto mt-8 max-w-2xl">
            <CsvDropzone />
          </div>
        </div>
      </section>

      <div className="mx-auto max-w-5xl px-4 pb-16 sm:px-6">
        {/* Interactive before/after preview */}
        <HomePreview />

        {/* 3 plain-French steps */}
        <section aria-label="Étapes de vérification" className="mt-16">
          <div className="mb-6 text-center">
            <h2 className="text-2xl font-bold tracking-tight text-slate-900">
              Comment ça fonctionne en 3 étapes
            </h2>
          </div>

          <div className="grid gap-4 sm:grid-cols-3">
            <Card className="flex flex-col justify-between">
              <div>
                <CardHeader>
                  <div className="mb-2 flex h-10 w-10 items-center justify-center rounded-xl bg-blue-50 text-blue-700">
                    <FileCheck2 className="h-5 w-5" aria-hidden="true" />
                  </div>
                  <CardTitle>1. Nettoyage automatique Excel</CardTitle>
                </CardHeader>
                <CardContent className="text-sm leading-relaxed text-slate-600">
                  Correction des accents cassés, restauration des zéros initiaux supprimés par
                  Excel et repérage des SIRET tronqués.
                </CardContent>
              </div>
              <div className="px-5 pb-4">
                <span className="inline-block rounded-md bg-slate-100 px-2 py-0.5 font-mono text-[11px] text-slate-600">
                  UTF-8 / CP1252 · Clé Luhn
                </span>
              </div>
            </Card>

            <Card className="flex flex-col justify-between">
              <div>
                <CardHeader>
                  <div className="mb-2 flex h-10 w-10 items-center justify-center rounded-xl bg-blue-50 text-blue-700">
                    <SearchCheck className="h-5 w-5" aria-hidden="true" />
                  </div>
                  <CardTitle>2. Vérification officielle INSEE</CardTitle>
                </CardHeader>
                <CardContent className="text-sm leading-relaxed text-slate-600">
                  Rapprochement avec la base publique SIRENE, alerte immédiate sur les sociétés
                  radiées et calcul de la TVA intracommunautaire.
                </CardContent>
              </div>
              <div className="px-5 pb-4">
                <span className="inline-block rounded-md bg-slate-100 px-2 py-0.5 font-mono text-[11px] text-slate-600">
                  Base SIRENE · Non-diffusibles protégés
                </span>
              </div>
            </Card>

            <Card className="flex flex-col justify-between">
              <div>
                <CardHeader>
                  <div className="mb-2 flex h-10 w-10 items-center justify-center rounded-xl bg-blue-50 text-blue-700">
                    <CheckCircle2 className="h-5 w-5" aria-hidden="true" />
                  </div>
                  <CardTitle>3. Export prêt pour votre PA</CardTitle>
                </CardHeader>
                <CardContent className="text-sm leading-relaxed text-slate-600">
                  Téléchargez votre fichier CSV ou Excel assaini ainsi que vos lots prêts pour
                  l&apos;Annuaire Chorus Pro, avec ré-import des statuts.
                </CardContent>
              </div>
              <div className="px-5 pb-4">
                <span className="inline-block rounded-md bg-slate-100 px-2 py-0.5 font-mono text-[11px] text-slate-600">
                  CSV / XLSX · Lots ≤ 5&nbsp;000 SIREN
                </span>
              </div>
            </Card>
          </div>
        </section>

        {/* Cross-link to the rest of the suite */}
        <section aria-label="Autres outils de pré-contrôle" className="mt-14">
          <div className="grid gap-4 sm:grid-cols-2">
            <Link
              href="/audit-facture"
              className="group flex items-start justify-between gap-4 rounded-xl border border-slate-200 bg-white p-5 shadow-xs transition-all hover:border-blue-300 hover:shadow-md"
            >
              <div className="flex gap-3.5">
                <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-slate-100 text-slate-800 group-hover:bg-blue-50 group-hover:text-blue-700">
                  <FileText className="h-5 w-5" aria-hidden="true" />
                </div>
                <div>
                  <h3 className="text-base font-semibold text-slate-900">
                    Audit de facture PDF (mentions 2027)
                  </h3>
                  <p className="mt-1 text-sm text-slate-600">
                    Vérifiez les 4 nouvelles mentions obligatoires du décret 2022-1299 sur vos
                    modèles de factures.
                  </p>
                </div>
              </div>
              <ArrowRight
                className="mt-1 h-4 w-4 shrink-0 text-slate-400 transition-transform group-hover:translate-x-0.5 group-hover:text-blue-700"
                aria-hidden="true"
              />
            </Link>

            <Link
              href="/factur-x"
              className="group flex items-start justify-between gap-4 rounded-xl border border-slate-200 bg-white p-5 shadow-xs transition-all hover:border-blue-300 hover:shadow-md"
            >
              <div className="flex gap-3.5">
                <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-slate-100 text-slate-800 group-hover:bg-blue-50 group-hover:text-blue-700">
                  <FileCode2 className="h-5 w-5" aria-hidden="true" />
                </div>
                <div>
                  <h3 className="text-base font-semibold text-slate-900">
                    Validateur &amp; générateur Factur-X 1.10
                  </h3>
                  <p className="mt-1 text-sm text-slate-600">
                    Contrôlez vos factures électroniques ou générez un spécimen conforme prêt pour
                    vos tests.
                  </p>
                </div>
              </div>
              <ArrowRight
                className="mt-1 h-4 w-4 shrink-0 text-slate-400 transition-transform group-hover:translate-x-0.5 group-hover:text-blue-700"
                aria-hidden="true"
              />
            </Link>
          </div>
        </section>

        {/* FAQ */}
        <HomeFaq />
      </div>
    </div>
  );
}
