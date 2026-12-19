"use client";

import { useRef, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { AlertCircle, FileText, Loader2, Lock, UploadCloud } from "lucide-react";

import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { ApiError, uploadPdfAuditJob } from "@/lib/api";
import { cn } from "@/lib/utils";

const MAX_PDF_BYTES = 10 * 1024 * 1024;

function validatePdfClient(file: File): string | null {
  if (!file.name.toLowerCase().endsWith(".pdf")) {
    return "Format non pris en charge. Déposez un fichier au format .pdf.";
  }
  if (file.size === 0) {
    return "Le fichier PDF sélectionné est vide.";
  }
  if (file.size > MAX_PDF_BYTES) {
    return "Le fichier PDF dépasse la taille maximale autorisée de 10 Mo.";
  }
  return null;
}

export function PdfDropzone() {
  const router = useRouter();
  const inputRef = useRef<HTMLInputElement>(null);
  const [isDragging, setIsDragging] = useState(false);
  const [isUploading, setIsUploading] = useState(false);
  const [selectedName, setSelectedName] = useState<string | null>(null);
  const [error, setError] = useState<{ status?: number; message: string } | null>(null);

  async function handleFile(file: File) {
    setError(null);
    const clientError = validatePdfClient(file);
    if (clientError) {
      setError({ message: clientError });
      return;
    }

    setSelectedName(file.name);
    setIsUploading(true);
    try {
      const { job_id } = await uploadPdfAuditJob(file);
      router.push(`/audit-facture/${job_id}`);
    } catch (err) {
      if (err instanceof ApiError) {
        setError({ status: err.status, message: err.message });
      } else {
        setError({
          message:
            "Impossible de joindre le serveur d'analyse. Vérifiez votre connexion et réessayez.",
        });
      }
      setIsUploading(false);
    }
  }

  return (
    <div className="space-y-4">
      <div
        role="button"
        tabIndex={0}
        aria-label="Zone de dépôt de facture PDF (.pdf, 10 Mo et 20 pages maximum)"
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
          accept=".pdf,application/pdf"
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
            ? `Envoi de « ${selectedName} » pour audit…`
            : "Glissez-déposez un modèle de facture PDF ici"}
        </p>
        <p className="mt-1.5 text-sm text-slate-600">
          Format accepté : <span className="font-medium text-slate-800">.pdf</span> (10 Mo et 20
          pages maximum)
        </p>

        <div className="mt-5">
          <Button type="button" variant="primary" disabled={isUploading} tabIndex={-1}>
            <FileText className="h-4 w-4" aria-hidden="true" />
            {isUploading ? "Audit en cours…" : "Choisir un fichier PDF"}
          </Button>
        </div>
      </div>

      {error && error.status === 402 && (
        <Alert>
          <Lock className="h-4 w-4" aria-hidden="true" />
          <AlertTitle>Audit gratuit déjà utilisé</AlertTitle>
          <AlertDescription className="space-y-2">
            <p>{error.message}</p>
            <Button asChild variant="outline" size="sm">
              <Link href="/connexion">Accéder à l&apos;Espace Cabinet</Link>
            </Button>
          </AlertDescription>
        </Alert>
      )}

      {error && error.status !== 402 && (
        <Alert variant="destructive">
          <AlertCircle className="h-4 w-4" aria-hidden="true" />
          <AlertTitle>Importation impossible</AlertTitle>
          <AlertDescription>{error.message}</AlertDescription>
        </Alert>
      )}
    </div>
  );
}
