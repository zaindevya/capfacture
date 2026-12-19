import { CheckCircle2, FileCheck2, Lock, SearchCheck } from "lucide-react";

import { CsvDropzone } from "@/components/csv-dropzone";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

export default function HomePage() {
  return (
    <div className="mx-auto max-w-5xl px-4 py-10 sm:px-6 sm:py-14">
      <section className="mx-auto max-w-3xl text-center">
        <span className="inline-flex items-center gap-1.5 rounded-full border border-blue-200 bg-blue-50 px-3 py-1 text-xs font-semibold text-blue-800">
          Conformité e-invoicing
        </span>
        <h1 className="mt-4 text-3xl font-bold tracking-tight text-slate-900 sm:text-4xl">
          Fiabilisez votre base clients avant la bascule en facturation électronique.
        </h1>
        <p className="mt-3 text-base leading-relaxed text-slate-600 sm:text-lg">
          Contrôlez vos SIREN, SIRET et numéros de TVA intracommunautaire, identifiez les
          entreprises radiées et préparez votre import vers votre Plateforme Agréée.
        </p>
      </section>

      <section className="mx-auto mt-8 max-w-2xl">
        <CsvDropzone />
        <p className="mt-3 flex items-center justify-center gap-2 text-center text-xs font-medium text-slate-600">
          <Lock className="h-3.5 w-3.5 text-emerald-700" aria-hidden="true" />
          Hébergé en UE · Suppression automatique sous 24h · Sans création de compte
        </p>
      </section>

      <section
        aria-label="Étapes de vérification"
        className="mt-14 grid gap-4 sm:grid-cols-3"
      >
        <Card>
          <CardHeader>
            <div className="mb-2 flex h-9 w-9 items-center justify-center rounded-lg bg-slate-100 text-slate-800">
              <FileCheck2 className="h-5 w-5" aria-hidden="true" />
            </div>
            <CardTitle>1. Nettoyage local immédiat</CardTitle>
          </CardHeader>
          <CardContent className="text-sm leading-relaxed text-slate-600">
            Détection automatique d&apos;encodage (CP1252, UTF-8), zéros initiaux restaurés,
            repérage des SIRET tronqués par Excel et contrôle Luhn / La Poste.
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <div className="mb-2 flex h-9 w-9 items-center justify-center rounded-lg bg-slate-100 text-slate-800">
              <SearchCheck className="h-5 w-5" aria-hidden="true" />
            </div>
            <CardTitle>2. Enrichissement SIRENE & TVA</CardTitle>
          </CardHeader>
          <CardContent className="text-sm leading-relaxed text-slate-600">
            Rapprochement avec la base officielle DINUM, signalement des entreprises fermées,
            protection des non-diffusibles et calcul de la TVA intracommunautaire.
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <div className="mb-2 flex h-9 w-9 items-center justify-center rounded-lg bg-slate-100 text-slate-800">
              <CheckCircle2 className="h-5 w-5" aria-hidden="true" />
            </div>
            <CardTitle>3. Export & Pont Annuaire PPF</CardTitle>
          </CardHeader>
          <CardContent className="text-sm leading-relaxed text-slate-600">
            Export CSV/Excel nettoyé et génération de lots conformes Chorus Pro (≤ 5 000 SIREN et
            ≤ 900 Ko par fichier) avec ré-import du statut PA.
          </CardContent>
        </Card>
      </section>
    </div>
  );
}
