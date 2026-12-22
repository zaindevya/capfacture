"use client";

import { useRef, useState } from "react";
import {
  AlertCircle,
  FileSpreadsheet,
  Loader2,
  PlayCircle,
  ShieldCheck,
  Sparkles,
  Trash2,
  UploadCloud,
} from "lucide-react";
import { useRouter } from "next/navigation";

import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { ApiError, uploadCsvJob } from "@/lib/api";
import { cn } from "@/lib/utils";

const MAX_FILE_BYTES = 25 * 1024 * 1024;
const ALLOWED_EXTENSIONS = [".csv", ".xlsx", ".xls"];

function validateFileClient(file: File): string | null {
  const lowerName = file.name.toLowerCase();
  const hasValidExt = ALLOWED_EXTENSIONS.some((ext) => lowerName.endsWith(ext));
  if (!hasValidExt) {
    return "Format non pris en charge. Déposez un fichier .csv, .xlsx ou .xls.";
  }
  if (file.size === 0) {
    return "Le fichier sélectionné est vide.";
  }
  if (file.size > MAX_FILE_BYTES) {
    return "Le fichier dépasse la taille maximale autorisée de 25 Mo.";
  }
  return null;
}

export function CsvDropzone() {
  const router = useRouter();
  const inputRef = useRef<HTMLInputElement>(null);
  const [isDragging, setIsDragging] = useState(false);
  const [isUploading, setIsUploading] = useState(false);
  const [selectedName, setSelectedName] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function handleFile(file: File) {
    setError(null);
    const clientError = validateFileClient(file);
    if (clientError) {
      setError(clientError);
      return;
    }

    setSelectedName(file.name);
    setIsUploading(true);
    try {
      const { job_id } = await uploadCsvJob(file);
      router.push(`/jobs/${job_id}`);
    } catch (err) {
      if (err instanceof ApiError) {
        setError(err.message);
      } else {
        setError(
          "Impossible de joindre le serveur d'analyse. Vérifiez votre connexion et réessayez."
        );
      }
      setIsUploading(false);
    }
  }

  async function handleSampleTest() {
    if (isUploading) return;
    setError(null);
    try {
      const res = await fetch("/samples/clients_exemple.csv");
      if (!res.ok) {
        throw new Error("Impossible de charger le fichier exemple.");
      }
      const blob = await res.blob();
      const sampleFile = new File([blob], "clients_exemple.csv", { type: "text/csv" });
      await handleFile(sampleFile);
    } catch {
      setError("Impossible de charger le fichier exemple pour le moment.");
    }
  }

  return (
    <div className="space-y-4">
      <div
        onClick={() => !isUploading && inputRef.current?.click()}
        onDragOver={(e) => {
          e.preventDefault();
          if (!isUploading) setIsDragging(true);
        }}
        onDragLeave={() => setIsDragging(false)}
        onDrop={(e) => {
          e.preventDefault();
          setIsDragging(false);
          if (isUploading) return;
          const file = e.dataTransfer.files?.[0];
          if (file) {
            void handleFile(file);
          }
        }}
        className={cn(
          "group relative flex cursor-pointer flex-col items-center justify-center rounded-2xl border-2 border-dashed bg-white px-6 py-11 text-center shadow-lg shadow-slate-900/[0.04] transition-all",
          isDragging
            ? "border-blue-600 bg-blue-50/70 ring-4 ring-blue-600/10"
            : "border-slate-300 hover:border-blue-500 hover:bg-slate-50/40",
          isUploading && "cursor-wait opacity-80"
        )}
      >
        <input
          ref={inputRef}
          type="file"
          accept=".csv,.xlsx,.xls"
          aria-label="Sélectionner un fichier clients (.csv, .xlsx, .xls)"
          className="sr-only"
          disabled={isUploading}
          onChange={(e) => {
            const file = e.target.files?.[0];
            if (file) {
              void handleFile(file);
            }
            e.target.value = "";
          }}
        />

        <div className="mb-4 flex h-14 w-14 items-center justify-center rounded-2xl bg-blue-50 text-blue-700 ring-1 ring-blue-100 transition-transform group-hover:scale-105">
          {isUploading ? (
            <Loader2 className="h-7 w-7 animate-spin" aria-hidden="true" />
          ) : (
            <UploadCloud className="h-7 w-7" aria-hidden="true" />
          )}
        </div>

        <p className="text-base font-semibold text-slate-900">
          {isUploading
            ? `Importation de « ${selectedName} » en cours…`
            : "Glissez-déposez votre fichier clients ici"}
        </p>
        <p className="mt-1.5 text-sm text-slate-600">
          Formats acceptés :{" "}
          <span className="font-medium text-slate-800">.csv, .xlsx, .xls</span> (25&nbsp;Mo
          maximum)
        </p>

        <div className="mt-5">
          <Button
            type="button"
            variant="primary"
            disabled={isUploading}
            onClick={(e) => {
              e.stopPropagation();
              if (!isUploading) inputRef.current?.click();
            }}
          >
            <FileSpreadsheet className="h-4 w-4" aria-hidden="true" />
            {isUploading ? "Analyse en cours…" : "Choisir un fichier sur mon ordinateur"}
          </Button>
        </div>
      </div>

      <div className="flex justify-center">
        <button
          type="button"
          disabled={isUploading}
          onClick={() => void handleSampleTest()}
          className="inline-flex items-center gap-2 rounded-full border border-blue-200 bg-blue-50/80 px-4 py-2 text-sm font-medium text-blue-800 shadow-2xs transition-colors hover:bg-blue-100/80 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-700 focus-visible:ring-offset-2 disabled:opacity-50"
        >
          <PlayCircle className="h-4 w-4 shrink-0 text-blue-700" aria-hidden="true" />
          Essayer en 1 clic avec un fichier exemple (8 clients fictifs)
        </button>
      </div>

      <div className="space-y-2.5 pt-1 text-center">
        <p className="text-xs leading-relaxed text-slate-600">
          Aucune donnée sensible requise : seules les colonnes Raison sociale, SIREN/SIRET et TVA
          suffisent (inutile d&apos;inclure e-mails, téléphones ou IBAN).
        </p>
        <div className="flex flex-wrap items-center justify-center gap-2 text-xs font-medium text-slate-700">
          <span className="inline-flex items-center gap-1.5 rounded-full border border-slate-200 bg-white px-3 py-1">
            <ShieldCheck className="h-3.5 w-3.5 text-emerald-700" aria-hidden="true" />
            Hébergé en France (Paris)
          </span>
          <span className="inline-flex items-center gap-1.5 rounded-full border border-slate-200 bg-white px-3 py-1">
            <Trash2 className="h-3.5 w-3.5 text-emerald-700" aria-hidden="true" />
            Purge auto 24h (ou 1 clic)
          </span>
          <span className="inline-flex items-center gap-1.5 rounded-full border border-slate-200 bg-white px-3 py-1">
            <Sparkles className="h-3.5 w-3.5 text-blue-700" aria-hidden="true" />
            Gratuit jusqu&apos;à 100 clients · Sans compte
          </span>
        </div>
      </div>

      {error && (
        <Alert variant="destructive">
          <AlertCircle className="h-4 w-4" aria-hidden="true" />
          <AlertTitle>Importation impossible</AlertTitle>
          <AlertDescription>{error}</AlertDescription>
        </Alert>
      )}
    </div>
  );
}
