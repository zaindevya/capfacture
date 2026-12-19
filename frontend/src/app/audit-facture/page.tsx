import { CheckCircle2, FileCheck2, Lock, Scale } from "lucide-react";

import { PdfDropzone } from "@/components/pdf-dropzone";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

export default function AuditFacturePage() {
  return (
    <div className="mx-auto max-w-5xl px-4 py-10 sm:px-6 sm:py-14">
      <section className="mx-auto max-w-3xl text-center">
        <span className="inline-flex items-center gap-1.5 rounded-full border border-blue-200 bg-blue-50 px-3 py-1 text-xs font-semibold text-blue-800">
          Audit mentions obligatoires 2026–2027
        </span>
        <h1 className="mt-4 text-3xl font-bold tracking-tight text-slate-900 sm:text-4xl">
          Vérifiez la conformité de vos modèles de factures PDF.
        </h1>
        <p className="mt-3 text-base leading-relaxed text-slate-600 sm:text-lg">
          Contrôlez les 4 nouvelles mentions issues du décret 2022-1299 (Art. 242 nonies A CGI)
          ainsi que les mentions B2B obligatoires du Code de commerce, et téléchargez un rapport
          d&apos;audit synthétique.
        </p>
      </section>

      <section className="mx-auto mt-8 max-w-2xl">
        <PdfDropzone />
        <p className="mt-3 flex items-center justify-center gap-2 text-center text-xs font-medium text-slate-600">
          <Lock className="h-3.5 w-3.5 text-emerald-700" aria-hidden="true" />
          1 audit gratuit sans compte · Traitement en UE · Suppression automatique sous 24h
        </p>
      </section>

      <section
        aria-label="Points contrôlés lors de l'audit"
        className="mt-14 grid gap-4 sm:grid-cols-3"
      >
        <Card>
          <CardHeader>
            <div className="mb-2 flex h-9 w-9 items-center justify-center rounded-lg bg-slate-100 text-slate-800">
              <FileCheck2 className="h-5 w-5" aria-hidden="true" />
            </div>
            <CardTitle>PDF natif ou scanné</CardTitle>
          </CardHeader>
          <CardContent className="text-sm leading-relaxed text-slate-600">
            Extraction directe du texte pour les PDF numériques, ou analyse visuelle à 200 DPI pour
            les factures numérisées.
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <div className="mb-2 flex h-9 w-9 items-center justify-center rounded-lg bg-slate-100 text-slate-800">
              <Scale className="h-5 w-5" aria-hidden="true" />
            </div>
            <CardTitle>4 nouvelles mentions 2027</CardTitle>
          </CardHeader>
          <CardContent className="text-sm leading-relaxed text-slate-600">
            SIREN client (clé Luhn), adresse de livraison distincte, nature de l&apos;opération et
            option TVA d&apos;après les débits.
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <div className="mb-2 flex h-9 w-9 items-center justify-center rounded-lg bg-slate-100 text-slate-800">
              <CheckCircle2 className="h-5 w-5" aria-hidden="true" />
            </div>
            <CardTitle>Rapport PDF exportable</CardTitle>
          </CardHeader>
          <CardContent className="text-sm leading-relaxed text-slate-600">
            Score de préparation sur 100, références légales et recommandations concrètes, en marque
            blanche pour les cabinets actifs.
          </CardContent>
        </Card>
      </section>
    </div>
  );
}
