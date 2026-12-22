"use client";

import { useState } from "react";
import Link from "next/link";
import { ArrowRight, CheckCircle2, Sparkles } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { cn } from "@/lib/utils";

type PreviewFilter = "all" | "valid" | "review" | "closed";

interface DemoRow {
  id: number;
  name: string;
  originId: string;
  cleanId: string;
  tva: string;
  statusLabel: string;
  statusVariant: "success" | "danger" | "purple" | "warning";
  note: string;
  category: Exclude<PreviewFilter, "all">;
}

const DEMO_ROWS: DemoRow[] = [
  {
    id: 1,
    name: "Boulangerie Dupont",
    originId: "4,43062E+13 (Excel)",
    cleanId: "443 061 841 00024",
    tva: "FR42443061841",
    statusLabel: "Valide",
    statusVariant: "success",
    note: "Format scientifique Excel réparé",
    category: "valid",
  },
  {
    id: 2,
    name: "Atelier Morel SAS",
    originId: "54209118 (zéro perdu)",
    cleanId: "054 209 118",
    tva: "FR19054209118",
    statusLabel: "Valide",
    statusVariant: "success",
    note: "Zéro initial restauré + SIRENE OK",
    category: "valid",
  },
  {
    id: 3,
    name: "Ancienne SARL Lefèvre",
    originId: "391 204 510",
    cleanId: "391 204 510",
    tva: "—",
    statusLabel: "Entreprise fermée",
    statusVariant: "danger",
    note: "Cessée dans la base SIRENE",
    category: "closed",
  },
  {
    id: 4,
    name: "Cabinet Martin (EI)",
    originId: "812 450 319",
    cleanId: "812 450 319",
    tva: "FR88812450319",
    statusLabel: "Non-diffusible",
    statusVariant: "purple",
    note: "Protection INSEE respectée",
    category: "review",
  },
  {
    id: 5,
    name: "Studio Lumière",
    originId: "Manquant",
    cleanId: "894 120 773 (suggéré)",
    tva: "—",
    statusLabel: "À vérifier",
    statusVariant: "warning",
    note: "Identifié par nom + code postal",
    category: "review",
  },
];

const FILTERS: { id: PreviewFilter; label: string }[] = [
  { id: "all", label: "Tous (5)" },
  { id: "valid", label: "Valides (2)" },
  { id: "review", label: "À vérifier (2)" },
  { id: "closed", label: "Fermée (1)" },
];

export function HomePreview() {
  const [filter, setFilter] = useState<PreviewFilter>("all");

  const visibleRows =
    filter === "all" ? DEMO_ROWS : DEMO_ROWS.filter((r) => r.category === filter);

  return (
    <section aria-label="Aperçu du résultat TiersCheck" className="mx-auto mt-14 max-w-5xl">
      <div className="mb-5 text-center">
        <span className="inline-flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-blue-700">
          <Sparkles className="h-3.5 w-3.5" aria-hidden="true" />
          Aperçu concret du résultat
        </span>
        <h2 className="mt-1.5 text-2xl font-bold tracking-tight text-slate-900">
          Voici ce que TiersCheck détecte en quelques secondes
        </h2>
      </div>

      <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-xl shadow-slate-900/[0.05]">
        {/* Window chrome */}
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 bg-slate-50/80 px-4 py-3 sm:px-6">
          <div className="flex items-center gap-2">
            <span className="flex gap-1.5" aria-hidden="true">
              <span className="h-2.5 w-2.5 rounded-full bg-slate-300" />
              <span className="h-2.5 w-2.5 rounded-full bg-slate-300" />
              <span className="h-2.5 w-2.5 rounded-full bg-slate-300" />
            </span>
            <span className="ml-2 font-mono text-xs font-medium text-slate-600">
              clients_exemple.xlsx — Pré-contrôle terminé
            </span>
          </div>

          <div className="flex flex-wrap items-center gap-2 text-xs">
            <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2.5 py-0.5 font-semibold text-emerald-800 ring-1 ring-emerald-200">
              <CheckCircle2 className="h-3 w-3" aria-hidden="true" />
              84 % prêts 2027
            </span>
            <span className="rounded-full bg-blue-50 px-2.5 py-0.5 font-semibold text-blue-800 ring-1 ring-blue-200">
              2 erreurs Excel réparées
            </span>
            <span className="rounded-full bg-red-50 px-2.5 py-0.5 font-semibold text-red-800 ring-1 ring-red-200">
              1 entreprise fermée
            </span>
          </div>
        </div>

        {/* Filter bar */}
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 px-4 py-3 sm:px-6">
          <p className="text-xs font-medium text-slate-600">
            Extrait interactif (données fictives) :
          </p>
          <div
            role="tablist"
            aria-label="Filtrer l'aperçu par statut"
            className="inline-flex rounded-lg bg-slate-100 p-1"
          >
            {FILTERS.map((f) => (
              <button
                key={f.id}
                type="button"
                role="tab"
                aria-selected={filter === f.id}
                onClick={() => setFilter(f.id)}
                className={cn(
                  "rounded-md px-2.5 py-1 text-xs font-medium transition-all",
                  filter === f.id
                    ? "bg-white text-slate-900 shadow-xs"
                    : "text-slate-600 hover:text-slate-900"
                )}
              >
                {f.label}
              </button>
            ))}
          </div>
        </div>

        {/* Table */}
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-slate-200 bg-slate-50/50 text-xs font-semibold uppercase tracking-wide text-slate-500">
              <tr>
                <th className="px-4 py-3 sm:px-6">Client</th>
                <th className="px-4 py-3">SIREN / SIRET (origine → corrigé)</th>
                <th className="hidden px-4 py-3 md:table-cell">TVA intra</th>
                <th className="px-4 py-3 sm:px-6">Diagnostic</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {visibleRows.map((row) => (
                <tr key={row.id} className="hover:bg-slate-50/60">
                  <td className="px-4 py-3 font-medium text-slate-900 sm:px-6">
                    {row.name}
                  </td>
                  <td className="px-4 py-3 font-mono text-xs">
                    <div className="font-semibold text-slate-900">{row.cleanId}</div>
                    <div className="text-slate-500">Origine : {row.originId}</div>
                  </td>
                  <td className="hidden px-4 py-3 font-mono text-xs text-slate-700 md:table-cell">
                    {row.tva}
                  </td>
                  <td className="px-4 py-3 sm:px-6">
                    <Badge variant={row.statusVariant}>{row.statusLabel}</Badge>
                    <p className="mt-1 text-xs text-slate-600">{row.note}</p>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {/* Bottom CTA strip */}
        <div className="flex flex-wrap items-center justify-between gap-3 border-t border-slate-200 bg-slate-50/70 px-4 py-3 text-xs sm:px-6">
          <span className="text-slate-600">
            Vous voulez aussi vérifier les mentions légales de vos factures PDF ?
          </span>
          <Link
            href="/audit-facture/exemple"
            className="inline-flex items-center gap-1 font-semibold text-blue-700 hover:text-blue-800 hover:underline"
          >
            Voir un exemple d&apos;audit de facture PDF
            <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
          </Link>
        </div>
      </div>
    </section>
  );
}
