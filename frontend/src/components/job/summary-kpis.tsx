import { AlertTriangle, Building2, CheckCircle2, Users } from "lucide-react";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import type { SummaryStats } from "@/lib/api";

interface SummaryKpisProps {
  stats: SummaryStats;
}

export function SummaryKpis({ stats }: SummaryKpisProps) {
  const validTotal = stats.valid_active + stats.fuzzy_matched;
  const toVerifyTotal =
    stats.missing_siren +
    stats.invalid_siren +
    stats.approximate_siret +
    stats.unresolved +
    (stats.siren_siret_mismatch ?? 0) +
    (stats.ambiguous_match ?? 0) +
    (stats.establishment_closed ?? 0) +
    (stats.establishment_not_found ?? 0);
  const nonDiffusibleTotal = stats.non_diffusible + stats.not_found_or_non_diffusible;

  return (
    <section
      aria-label="Synthèse de l'analyse"
      className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4"
    >
      <Card>
        <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
          <CardTitle className="text-sm font-medium text-slate-600">
            Total clients analysés
          </CardTitle>
          <Users className="h-4 w-4 text-slate-500" aria-hidden="true" />
        </CardHeader>
        <CardContent>
          <div className="text-2xl font-bold text-slate-900">
            {stats.total_rows.toLocaleString("fr-FR")}
          </div>
          <p className="mt-1 text-xs text-slate-600">
            {stats.duplicate_siren > 0
              ? `${stats.duplicate_siren} doublon(s) SIREN détecté(s)`
              : "Aucun doublon SIREN détecté"}
          </p>
        </CardContent>
      </Card>

      <Card>
        <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
          <CardTitle className="text-sm font-medium text-slate-600">
            SIREN / SIRET valides
          </CardTitle>
          <CheckCircle2 className="h-4 w-4 text-emerald-700" aria-hidden="true" />
        </CardHeader>
        <CardContent>
          <div className="text-2xl font-bold text-emerald-800">
            {validTotal.toLocaleString("fr-FR")}
          </div>
          <p className="mt-1 text-xs text-slate-600">
            {stats.tva_computed > 0
              ? `${stats.tva_computed} n° TVA théorique(s) calculé(s)`
              : `${stats.valid_local_siren} SIREN valides localement`}
          </p>
        </CardContent>
      </Card>

      <Card>
        <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
          <CardTitle className="text-sm font-medium text-slate-600">
            Erreurs à vérifier
          </CardTitle>
          <AlertTriangle className="h-4 w-4 text-amber-700" aria-hidden="true" />
        </CardHeader>
        <CardContent>
          <div className="text-2xl font-bold text-amber-800">
            {toVerifyTotal.toLocaleString("fr-FR")}
          </div>
          <p className="mt-1 text-xs text-slate-600">
            {stats.missing_siren} manquant(s) · {stats.approximate_siret} SIRET Excel tronqué(s)
          </p>
        </CardContent>
      </Card>

      <Card>
        <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
          <CardTitle className="text-sm font-medium text-slate-600">
            Alertes SIRENE
          </CardTitle>
          <Building2 className="h-4 w-4 text-red-700" aria-hidden="true" />
        </CardHeader>
        <CardContent>
          <div className="text-2xl font-bold text-slate-900">
            {(stats.closed_entities + nonDiffusibleTotal).toLocaleString("fr-FR")}
          </div>
          <p className="mt-1 text-xs text-slate-600">
            {stats.closed_entities} entreprise(s) fermée(s) · {nonDiffusibleTotal} non-diffusible(s)
          </p>
        </CardContent>
      </Card>
    </section>
  );
}
