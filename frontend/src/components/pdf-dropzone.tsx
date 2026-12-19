"use client";

import { useRef, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { AlertCircle, Eye, FileText, Loader2, Lock, UploadCloud } from "lucide-react";

import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { ApiError, createCheckoutSession, uploadPdfAuditJob } from "@/lib/api";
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
  const [isCheckingOut, setIsCheckingOut] = useState(false);
  const [selectedName, setSelectedName] = useState<string | null>(null);
  const [error, setError] = useState<{ status?: number; message: string } | null>(null);
  const [checkoutError, setCheckoutError] = useState<string | null>(null);

  async function handleCabinetCheckout() {
    setCheckoutError(null);
    setIsCheckingOut(true);
    try {
      const { checkout_url } = await createCheckoutSession("CABINET_PASS");
      window.location.href = checkout_url;
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        router.push("/connexion");
        return;
      }
      setCheckoutError(
        err instanceof ApiError
          ? err.message
          : "Impossible d'initialiser le paiement Stripe. Veuillez réessayer."
      );
      setIsCheckingOut(false);
    }
  }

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
          accept=".pdf,application/pdf"
          aria-label="Sélectionner une facture PDF (.pdf, 10 Mo et 20 pages maximum)"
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
          <Button
            type="button"
            variant="primary"
            disabled={isUploading}
            onClick={(e) => {
              e.stopPropagation();
              if (!isUploading) inputRef.current?.click();
            }}
          >
            <FileText className="h-4 w-4" aria-hidden="true" />
            {isUploading ? "Audit en cours…" : "Choisir un fichier PDF"}
          </Button>
        </div>
      </div>

      <div className="flex justify-center">
        <Link
          href="/audit-facture/exemple"
          className="inline-flex items-center gap-2 rounded-full border border-blue-200 bg-blue-50/80 px-4 py-2 text-sm font-medium text-blue-800 shadow-2xs transition-colors hover:bg-blue-100/80 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-700 focus-visible:ring-offset-2"
        >
          <Eye className="h-4 w-4 shrink-0 text-blue-700" aria-hidden="true" />
          Voir un exemple d&apos;audit de facture
        </Link>
      </div>

      <div className="space-y-1 text-center text-xs leading-relaxed text-slate-600">
        <p className="flex items-center justify-center gap-1.5 font-medium">
          <Lock className="h-3.5 w-3.5 shrink-0 text-emerald-700" aria-hidden="true" />
          Hébergé en France / UE (Paris) · Suppression automatique sous 24h (ou immédiate) · Vos
          factures ne sont jamais utilisées pour entraîner l&apos;IA.
        </p>
        <p>
          Conseil : vous pouvez masquer vos montants ou coordonnées bancaires sur votre spécimen
          avant de tester.
        </p>
      </div>

      {error && error.status === 402 && (
        <Alert>
          <Lock className="h-4 w-4" aria-hidden="true" />
          <AlertTitle>Audit gratuit déjà utilisé</AlertTitle>
          <AlertDescription className="space-y-3">
            <p>{error.message}</p>
            <div className="flex flex-wrap items-center gap-2">
              <Button
                type="button"
                variant="primary"
                size="sm"
                disabled={isCheckingOut}
                onClick={() => void handleCabinetCheckout()}
              >
                {isCheckingOut && <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />}
                Activer le Pack Cabinet — 299 € HT
              </Button>
              <Button asChild variant="outline" size="sm">
                <Link href="/tarifs">Voir les tarifs</Link>
              </Button>
            </div>
            {checkoutError && (
              <p className="text-xs font-medium text-red-700">{checkoutError}</p>
            )}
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
