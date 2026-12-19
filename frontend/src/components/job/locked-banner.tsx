"use client";

import { useState } from "react";
import { AlertCircle, Loader2, Lock, Sparkles } from "lucide-react";

import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { ApiError, createCheckoutSession } from "@/lib/api";

interface LockedBannerProps {
  jobId: string;
  remainingRows: number;
}

export function LockedBanner({ jobId, remainingRows }: LockedBannerProps) {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleUnlock() {
    setError(null);
    setLoading(true);
    try {
      const { checkout_url } = await createCheckoutSession("SME_UNLOCK", jobId);
      window.location.href = checkout_url;
    } catch (err) {
      if (err instanceof ApiError) {
        setError(err.message);
      } else {
        setError("Impossible de joindre le service de paiement. Veuillez réessayer.");
      }
      setLoading(false);
    }
  }

  return (
    <div className="relative">
      <div
        aria-hidden="true"
        className="pointer-events-none select-none overflow-hidden rounded-xl border border-slate-200 bg-white/70 p-4 blur-[3px]"
      >
        <div className="space-y-2.5 text-xs text-slate-400">
          <div className="h-4 w-3/4 rounded bg-slate-200" />
          <div className="h-4 w-5/6 rounded bg-slate-200" />
          <div className="h-4 w-2/3 rounded bg-slate-200" />
        </div>
      </div>

      <Card className="mt-4 border-blue-200 bg-gradient-to-br from-blue-50 via-white to-slate-50 shadow-sm">
        <CardContent className="space-y-4 p-6">
          <div className="flex flex-col items-start justify-between gap-4 sm:flex-row sm:items-center">
            <div className="space-y-1.5">
              <div className="inline-flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-blue-800">
                <Lock className="h-3.5 w-3.5" aria-hidden="true" />
                {remainingRows > 0
                  ? `${remainingRows.toLocaleString("fr-FR")} ligne(s) supplémentaire(s) masquée(s)`
                  : "Export complet verrouillé"}
              </div>
              <h3 className="text-lg font-bold text-slate-900">
                Débloquer le fichier complet et le lot Annuaire PPF — 79 € HT (paiement unique)
              </h3>
              <p className="text-sm text-slate-600">
                Inclut l&apos;enrichissement SIRENE de toutes les lignes, l&apos;export CSV/Excel
                nettoyé et le lot ZIP conforme Chorus Pro (≤ 5 000 SIREN / ≤ 900 Ko).
              </p>
            </div>

            <Button
              variant="primary"
              size="lg"
              className="shrink-0"
              disabled={loading}
              onClick={() => void handleUnlock()}
            >
              {loading ? (
                <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
              ) : (
                <Sparkles className="h-4 w-4" aria-hidden="true" />
              )}
              {loading ? "Redirection vers Stripe…" : "Débloquer pour 79 € HT"}
            </Button>
          </div>

          {error && (
            <Alert variant="destructive">
              <AlertCircle className="h-4 w-4" aria-hidden="true" />
              <AlertTitle>Paiement indisponible</AlertTitle>
              <AlertDescription>{error}</AlertDescription>
            </Alert>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
