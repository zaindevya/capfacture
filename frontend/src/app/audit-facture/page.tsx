import type { Metadata } from "next";
import { CheckCircle2, FileCheck2, Scale } from "lucide-react";

import { PdfDropzone } from "@/components/pdf-dropzone";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

export const metadata: Metadata = {
  title: "Audit de facture PDF (mentions 2027)",
};

export default function AuditFacturePage() {
  return (
    <div>
      <section className="hero-surface border-b border-slate-200/70 px-4 pb-12 pt-10 sm:px-6 sm:pb-14 sm:pt-14">
        <div className="mx-auto max-w-5xl">
          <div className="mx-auto max-w-3xl text-center">
            <span className="inline-flex items-center gap-1.5 rounded-full border border-blue-200 bg-blue-50 px-3.5 py-1 text-xs font-semibold text-blue-800">
              Audit mentions obligatoires 2026–2027 · 1er audit gratuit
            </span>
            <h1 className="mt-4 text-3xl font-extrabold tracking-tight text-slate-900 sm:text-4xl">
              Vérifiez la conformité de vos modèles de factures PDF.
            </h1>
            <p className="mt-3 text-base leading-relaxed text-slate-600 sm:text-lg">
              Contrôlez les 4 nouvelles mentions issues du décret 2022-1299 (Art. 242 nonies A CGI)
              ainsi que les mentions B2B obligatoires du Code de commerce, et téléchargez un rapport
              d&apos;audit synthétique.
            </p>
          </div>

          <div className="mx-auto mt-8 max-w-2xl">
            <PdfDropzone />
          </div>
        </div>
      </section>

      <div className="mx-auto max-w-5xl px-4 py-12 sm:px-6">
        <section
          aria-label="Points contrôlés lors de l'audit"
          className="grid gap-4 sm:grid-cols-3"
        >
          <Card className="flex flex-col justify-between">
            <div>
              <CardHeader>
                <div className="mb-2 flex h-10 w-10 items-center justify-center rounded-xl bg-blue-50 text-blue-700">
                  <FileCheck2 className="h-5 w-5" aria-hidden="true" />
                </div>
                <CardTitle>PDF numérique ou scanné</CardTitle>
              </CardHeader>
              <CardContent className="text-sm leading-relaxed text-slate-600">
                Lecture directe de vos factures générées par logiciel comme de vos documents
                numérisés ou photographiés.
              </CardContent>
            </div>
            <div className="px-5 pb-4">
              <span className="inline-block rounded-md bg-slate-100 px-2 py-0.5 font-mono text-[11px] text-slate-600">
                PDF natif &amp; scan 200 DPI
              </span>
            </div>
          </Card>

          <Card className="flex flex-col justify-between">
            <div>
              <CardHeader>
                <div className="mb-2 flex h-10 w-10 items-center justify-center rounded-xl bg-blue-50 text-blue-700">
                  <Scale className="h-5 w-5" aria-hidden="true" />
                </div>
                <CardTitle>4 nouvelles mentions 2027</CardTitle>
              </CardHeader>
              <CardContent className="text-sm leading-relaxed text-slate-600">
                SIREN du client, adresse de livraison distincte, nature de l&apos;opération et
                option TVA d&apos;après les débits.
              </CardContent>
            </div>
            <div className="px-5 pb-4">
              <span className="inline-block rounded-md bg-slate-100 px-2 py-0.5 font-mono text-[11px] text-slate-600">
                Décret 2022-1299 · Clé Luhn
              </span>
            </div>
          </Card>

          <Card className="flex flex-col justify-between">
            <div>
              <CardHeader>
                <div className="mb-2 flex h-10 w-10 items-center justify-center rounded-xl bg-blue-50 text-blue-700">
                  <CheckCircle2 className="h-5 w-5" aria-hidden="true" />
                </div>
                <CardTitle>Rapport PDF exportable</CardTitle>
              </CardHeader>
              <CardContent className="text-sm leading-relaxed text-slate-600">
                Score de préparation sur 100, références légales exactes et recommandations
                concrètes, en marque blanche pour les cabinets.
              </CardContent>
            </div>
            <div className="px-5 pb-4">
              <span className="inline-block rounded-md bg-slate-100 px-2 py-0.5 font-mono text-[11px] text-slate-600">
                Export PDF · Marque blanche
              </span>
            </div>
          </Card>
        </section>
      </div>
    </div>
  );
}
