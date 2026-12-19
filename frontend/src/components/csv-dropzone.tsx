"use client";

import { useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { AlertCircle, FileSpreadsheet, Loader2, Lock, UploadCloud } from "lucide-react";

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
        role="button"
        tabIndex={0}
        aria-label="Zone de dépôt de fichier clients (.csv, .xlsx, .xls, 25 Mo maximum)"
        onClick={() => !isUploading && inputRef.current?.click()}
        onKeyDown={(e) => {
          if ((e.key === "Enter" || e.key === " ") && !isUploading) {
            e.preventDefault();
            inputRef.current?.click();
          }
        }}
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
          "group relative flex cursor-pointer flex-col items-center justify-center rounded-2xl border-2 border-dashed px-6 py-12 text-center transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-slate-900 focus-visible:ring-offset-2",
          isDragging
            ? "border-blue-700 bg-blue-50/70"
            : "border-slate-300 bg-white hover:border-blue-600 hover:bg-slate-50/60",
          isUploading && "cursor-wait opacity-80"
        )}
      >
        <input
          ref={inputRef}
          type="file"
          accept=".csv,.xlsx,.xls"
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

        <div className="mb-4 flex h-14 w-14 items-center justify-center rounded-full bg-blue-50 text-blue-700">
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
          Formats acceptés : <span className="font-medium text-slate-800">.csv, .xlsx, .xls</span>{" "}
          (25 Mo maximum)
        </p>

        <div className="mt-5">
          <Button type="button" variant="primary" disabled={isUploading} tabIndex={-1}>
            <FileSpreadsheet className="h-4 w-4" aria-hidden="true" />
            {isUploading ? "Analyse en cours…" : "Choisir un fichier sur mon ordinateur"}
          </Button>
        </div>
      </div>

      <div className="flex justify-center">
        <Button
          type="button"
          variant="ghost"
          size="sm"
          disabled={isUploading}
          onClick={() => void handleSampleTest()}
          className="text-slate-700 underline-offset-4 hover:underline"
        >
          Tester avec un fichier exemple (8 clients fictifs)
        </Button>
      </div>

      <div className="space-y-1 text-center text-xs leading-relaxed text-slate-600">
        <p>
          Aucune donnée sensible requise : seules les colonnes Raison sociale, SIREN/SIRET et TVA
          suffisent (inutile d&apos;inclure e-mails, téléphones ou IBAN).
        </p>
        <p className="flex items-center justify-center gap-1.5 font-medium">
          <Lock className="h-3.5 w-3.5 shrink-0 text-emerald-700" aria-hidden="true" />
          Hébergé en France / UE · Suppression automatique sous 24h (ou immédiate en 1 clic) · Sans
          création de compte
        </p>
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
