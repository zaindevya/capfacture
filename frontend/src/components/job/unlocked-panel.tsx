"use client";

import { useRef, useState } from "react";
import {
  AlertCircle,
  CheckCircle2,
  Download,
  ExternalLink,
  FileArchive,
  FileSpreadsheet,
  FileText,
  Loader2,
  Upload,
} from "lucide-react";

import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import {
  ApiError,
  downloadJobExport,
  importAnnuaireResults,
  type AnnuaireImportResponse,
} from "@/lib/api";

interface UnlockedPanelProps {
  jobId: string;
  onAnnuaireImported: () => Promise<void>;
}

export function UnlockedPanel({ jobId, onAnnuaireImported }: UnlockedPanelProps) {
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [downloading, setDownloading] = useState<string | null>(null);
  const [importing, setImporting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [annuaireNote, setAnnuaireNote] = useState<string | null>(null);
  const [importSummary, setImportSummary] = useState<AnnuaireImportResponse | null>(null);

  async function handleExport(format: "csv" | "xlsx" | "annuaire_txt") {
    setError(null);
    if (format === "annuaire_txt") {
      setAnnuaireNote(null);
    }
    setDownloading(format);
    try {
      const meta = await downloadJobExport(jobId, format);
      if (format === "annuaire_txt" && meta.includedSirens !== undefined) {
        const excluded = meta.excludedRows ?? 0;
        setAnnuaireNote(
          `Lot Annuaire généré : ${meta.includedSirens} SIREN actif(s) inclus, ${excluded} ligne(s) exclue(s) (fermées, non-diffusibles ou non confirmées).`
        );
      }
    } catch (err) {
      if (err instanceof ApiError) {
        setError(err.message);
      } else {
        setError("Erreur lors du téléchargement du fichier.");
      }
    } finally {
      setDownloading(null);
    }
  }

  async function handleImport(file: File) {
    setError(null);
    setImportSummary(null);
    setImporting(true);
    try {
      const result = await importAnnuaireResults(jobId, file);
      setImportSummary(result);
      await onAnnuaireImported();
    } catch (err) {
      if (err instanceof ApiError) {
        setError(err.message);
      } else {
        setError("Impossible d'importer le fichier Chorus Pro.");
      }
    } finally {
      setImporting(false);
    }
  }

  return (
    <div className="space-y-4">
      {error && (
        <Alert variant="destructive">
          <AlertCircle className="h-4 w-4" aria-hidden="true" />
          <AlertTitle>Action impossible</AlertTitle>
          <AlertDescription>{error}</AlertDescription>
        </Alert>
      )}

      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Exports nettoyés &amp; lots Annuaire</CardTitle>
            <CardDescription>
              Téléchargez votre fichier clients vérifié ou les lots SIREN prêts pour Chorus Pro.
            </CardDescription>
          </CardHeader>
          <CardContent className="flex flex-wrap gap-3">
            <Button
              variant="primary"
              disabled={downloading !== null}
              onClick={() => void handleExport("csv")}
            >
              {downloading === "csv" ? (
                <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
              ) : (
                <FileText className="h-4 w-4" aria-hidden="true" />
              )}
              Exporter CSV nettoyé
            </Button>

            <Button
              variant="outline"
              disabled={downloading !== null}
              onClick={() => void handleExport("xlsx")}
            >
              {downloading === "xlsx" ? (
                <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
              ) : (
                <FileSpreadsheet className="h-4 w-4" aria-hidden="true" />
              )}
              Exporter Excel (.xlsx)
            </Button>

            <Button
              variant="outline"
              disabled={downloading !== null}
              onClick={() => void handleExport("annuaire_txt")}
            >
              {downloading === "annuaire_txt" ? (
                <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
              ) : (
                <FileArchive className="h-4 w-4" aria-hidden="true" />
              )}
              Lot Annuaire PPF (.zip)
            </Button>
            {annuaireNote && (
              <p className="w-full text-xs text-slate-600">{annuaireNote}</p>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Pont Annuaire PPF (Chorus Pro)</CardTitle>
            <CardDescription>
              Déposez les fichiers <code className="font-mono text-xs">.txt</code> du ZIP sur{" "}
              <a
                href="https://facturation.chorus-pro.gouv.fr"
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1 font-medium text-blue-700 underline underline-offset-2 hover:text-blue-900"
              >
                facturation.chorus-pro.gouv.fr
                <ExternalLink className="h-3 w-3" aria-hidden="true" />
              </a>{" "}
              (≤ 5 000 SIREN / ≤ 900 Ko), puis ré-importez le CSV de résultats ici.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            <input
              ref={fileInputRef}
              type="file"
              accept=".csv,.txt"
              className="sr-only"
              disabled={importing}
              onChange={(e) => {
                const file = e.target.files?.[0];
                if (file) {
                  void handleImport(file);
                }
                e.target.value = "";
              }}
            />

            <Button
              variant="secondary"
              disabled={importing}
              onClick={() => fileInputRef.current?.click()}
            >
              {importing ? (
                <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
              ) : (
                <Upload className="h-4 w-4" aria-hidden="true" />
              )}
              {importing
                ? "Importation des statuts PA…"
                : "Ré-importer le CSV de résultats Chorus Pro"}
            </Button>

            {importSummary && (
              <Alert variant="success">
                <CheckCircle2 className="h-4 w-4" aria-hidden="true" />
                <AlertTitle>Statuts Annuaire mis à jour</AlertTitle>
                <AlertDescription>
                  {importSummary.matched} SIREN(s) rapproché(s), {importSummary.unmatched} non
                  trouvé(s) sur {importSummary.total} ligne(s).
                </AlertDescription>
              </Alert>
            )}
          </CardContent>
        </Card>
      </div>

      <p className="flex items-center gap-1.5 text-xs text-slate-500">
        <Download className="h-3.5 w-3.5" aria-hidden="true" />
        Les fichiers et résultats restent disponibles pendant 24h avant suppression automatique.
      </p>
    </div>
  );
}
