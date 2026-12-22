"use client";

import { useMemo, useState } from "react";

import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { Tabs, TabsList, TabsTrigger } from "@/components/ui/tabs";
import type { CleanRowItem } from "@/lib/api";
import {
  getPaStatusPresentation,
  getRowStatusPresentation,
} from "@/lib/status-labels";

interface PreviewTableProps {
  rows: CleanRowItem[];
  totalRows: number;
  isUnlocked: boolean;
}

type FilterTab = "all" | "valid" | "review" | "closed";

const TVA_THEORETICAL_NOTE_FR =
  "TVA théorique calculée depuis le SIREN (non applicable en cas de franchise en base de TVA ou entité non assujettie)";

function extractRawIdentifier(raw: Record<string, unknown>): string {
  for (const [k, v] of Object.entries(raw)) {
    const lower = k.toLowerCase();
    if ((lower.includes("siret") || lower.includes("siren")) && v != null && String(v).trim()) {
      return String(v).trim();
    }
  }
  return "—";
}

export function PreviewTable({ rows, totalRows, isUnlocked }: PreviewTableProps) {
  const [tab, setTab] = useState<FilterTab>("all");

  const filteredRows = useMemo(() => {
    if (tab === "all") return rows;
    return rows.filter((row) => getRowStatusPresentation(row.status).category === tab);
  }, [rows, tab]);

  const hasTheoreticalTva = useMemo(
    () =>
      filteredRows.some(
        (row) =>
          Boolean(row.enriched_data?.tva_intra) &&
          Boolean(
            row.enriched_data?.tva_computed ||
              row.enriched_data?.tva_status === "CALCULATED_THEORETICAL" ||
              row.enriched_data?.tva_source === "CALCULATED"
          )
      ),
    [filteredRows]
  );

  return (
    <Card>
      <CardHeader className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <CardTitle>
            Aperçu des lignes ({rows.length.toLocaleString("fr-FR")} sur{" "}
            {totalRows.toLocaleString("fr-FR")})
          </CardTitle>
          <p className="mt-1 text-xs text-slate-600">
            {isUnlocked
              ? "Fichier complet déverrouillé. Comparaison des données d'origine et des données SIRENE."
              : totalRows <= 100
                ? "Aperçu complet des lignes analysées (comparaison données d'origine et SIRENE)."
                : "L'aperçu gratuit affiche les 100 premières lignes enrichies via l'API SIRENE."}
          </p>
        </div>

        <Tabs value={tab} onValueChange={(v) => setTab(v as FilterTab)}>
          <TabsList aria-label="Filtrer les lignes par statut">
            <TabsTrigger value="all">Tous</TabsTrigger>
            <TabsTrigger value="valid">Valides</TabsTrigger>
            <TabsTrigger value="review">À vérifier</TabsTrigger>
            <TabsTrigger value="closed">Fermées</TabsTrigger>
          </TabsList>
        </Tabs>
      </CardHeader>

      <CardContent className="p-0">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead className="w-14">#</TableHead>
              <TableHead>Raison sociale (origine → officielle)</TableHead>
              <TableHead>SIREN / SIRET (origine → nettoyé)</TableHead>
              <TableHead>TVA intracommunautaire</TableHead>
              <TableHead>Statut pré-contrôle</TableHead>
              <TableHead>Statut Annuaire PA</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {filteredRows.length === 0 ? (
              <TableRow>
                <TableCell colSpan={6} className="py-8 text-center text-sm text-slate-600">
                  Aucune ligne ne correspond à ce filtre dans l&apos;aperçu affiché.
                </TableCell>
              </TableRow>
            ) : (
              filteredRows.map((row) => {
                const enriched = row.enriched_data;
                const statusInfo = getRowStatusPresentation(row.status);
                const paInfo = getPaStatusPresentation(
                  enriched?.pa_status,
                  enriched?.pa_routing_id
                );
                const rawName = enriched?.raw_name || "—";
                const officialName = enriched?.raison_sociale || rawName;
                const rawId = extractRawIdentifier(row.raw_data || {});
                const flags = enriched?.flags || [];
                const isApproxSiret = Boolean(
                  enriched?.route_to_fuzzy || flags.includes("APPROXIMATE_SIRET")
                );
                const hasTvaSirenMismatch = flags.includes("TVA_SIREN_MISMATCH");
                const hasInvalidTva =
                  flags.includes("INVALID_TVA") ||
                  (Boolean(enriched?.tva_intra) && enriched?.tva_valid === false);
                const isTheoreticalTva = Boolean(
                  enriched?.tva_computed ||
                    enriched?.tva_status === "CALCULATED_THEORETICAL" ||
                    enriched?.tva_source === "CALCULATED"
                );
                const cleanId = isApproxSiret
                  ? row.matched_siren || "SIRET tronqué (Excel)"
                  : enriched?.siret || row.matched_siren || enriched?.siren || "—";

                return (
                  <TableRow key={row.row_index}>
                    <TableCell className="font-mono text-xs text-slate-500">
                      {row.row_index + 1}
                    </TableCell>

                    <TableCell>
                      <div className="font-medium text-slate-900">{officialName}</div>
                      {officialName !== rawName && (
                        <div className="mt-0.5 text-xs text-slate-500">
                          Origine : {rawName}
                        </div>
                      )}
                    </TableCell>

                    <TableCell className="font-mono text-xs">
                      <div
                        className={
                          isApproxSiret && !row.matched_siren
                            ? "font-sans font-medium text-amber-800"
                            : "font-semibold text-slate-900"
                        }
                      >
                        {cleanId}
                      </div>
                      {rawId !== cleanId && (
                        <div className="mt-0.5 text-slate-500">Origine : {rawId}</div>
                      )}
                    </TableCell>

                    <TableCell className="font-mono text-xs">
                      {enriched?.tva_intra ? (
                        <div>
                          <span
                            className={
                              hasTvaSirenMismatch || hasInvalidTva
                                ? "font-medium text-red-700"
                                : "font-medium text-slate-900"
                            }
                          >
                            {enriched.tva_intra}
                          </span>
                          {hasTvaSirenMismatch ? (
                            <div className="mt-0.5 font-sans text-[11px] font-medium text-red-700">
                              Ne correspond pas au SIREN
                            </div>
                          ) : hasInvalidTva ? (
                            <div className="mt-0.5 font-sans text-[11px] font-medium text-red-700">
                              TVA invalide
                            </div>
                          ) : (
                            isTheoreticalTva && (
                              <span
                                title={TVA_THEORETICAL_NOTE_FR}
                                aria-label={TVA_THEORETICAL_NOTE_FR}
                                className="ml-1.5 cursor-help font-sans text-[11px] font-medium text-blue-700 underline decoration-dotted underline-offset-2"
                              >
                                (théorique)
                              </span>
                            )
                          )}
                        </div>
                      ) : (
                        <span className="font-sans text-slate-400">—</span>
                      )}
                    </TableCell>

                    <TableCell>
                      <Badge variant={statusInfo.variant}>{statusInfo.label}</Badge>
                      {statusInfo.detail && (
                        <div className="mt-1 text-xs text-slate-600">{statusInfo.detail}</div>
                      )}
                    </TableCell>

                    <TableCell>
                      <Badge variant={paInfo.variant}>{paInfo.label}</Badge>
                      {paInfo.routingId && (
                        <div className="mt-1 font-mono text-[11px] text-slate-600">
                          {paInfo.routingId}
                        </div>
                      )}
                    </TableCell>
                  </TableRow>
                );
              })
            )}
          </TableBody>
        </Table>
        {hasTheoreticalTva && (
          <p className="border-t border-slate-100 px-4 py-2.5 text-xs text-slate-600">
            {TVA_THEORETICAL_NOTE_FR}.
          </p>
        )}
      </CardContent>
    </Card>
  );
}
