"use client";

import { useState } from "react";
import Link from "next/link";
import { AlertCircle, Building2, Loader2, Lock, Sparkles } from "lucide-react";

import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { ApiError, type BillingPlan, createCheckoutSession } from "@/lib/api";

interface LockedBannerProps {
  jobId: string;
  remainingRows: number;
}

export function LockedBanner({ jobId, remainingRows }: LockedBannerProps) {
  const [loadingPlan, setLoadingPlan] = useState<BillingPlan | null>(null);
  const [needsAuth, setNeedsAuth] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleUnlock(plan: BillingPlan) {
    setError(null);
    setNeedsAuth(false);
    setLoadingPlan(plan);
    try {
      const { checkout_url } = await createCheckoutSession(plan, jobId);
      window.location.href = checkout_url;
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        setNeedsAuth(true);
      } else if (err instanceof ApiError) {
        setError(err.message);
      } else {
        setError("Impossible de joindre le service de paiement. Veuillez réessayer.");
      }
      setLoadingPlan(null);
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
          <div className="flex flex-col items-start justify-between gap-4 lg:flex-row lg:items-center">
            <div className="space-y-1.5">
              <div className="inline-flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-blue-800">
                <Lock className="h-3.5 w-3.5" aria-hidden="true" />
                {remainingRows > 0
                  ? `${remainingRows.toLocaleString("fr-FR")} ligne(s) supplémentaire(s) masquée(s)`
                  : "Export complet verrouillé"}
              </div>
              <h3 className="text-lg font-bold text-slate-900">
                Débloquer ce fichier et vos prochains imports — Pass PME 49 € HT (fichiers illimités)
              </h3>
              <p className="text-sm text-slate-600">
                Paiement unique valable jusqu&apos;au 31/10/2027 : fichiers clients illimités,
                export CSV/Excel nettoyé, lots ZIP Chorus Pro (≤ 5 000 SIREN / ≤ 900 Ko) et
                10 audits de factures PDF.
              </p>
            </div>

            <div className="flex shrink-0 flex-col gap-2 sm:flex-row">
              <Button
                variant="primary"
                size="lg"
                disabled={loadingPlan !== null}
                onClick={() => void handleUnlock("PME_PASS")}
              >
                {loadingPlan === "PME_PASS" ? (
                  <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
                ) : (
                  <Sparkles className="h-4 w-4" aria-hidden="true" />
                )}
                {loadingPlan === "PME_PASS"
                  ? "Redirection vers Stripe…"
                  : "Pass PME — 49 € HT"}
              </Button>
              <Button
                variant="outline"
                size="lg"
                disabled={loadingPlan !== null}
                onClick={() => void handleUnlock("CABINET_PASS")}
              >
                {loadingPlan === "CABINET_PASS" ? (
                  <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
                ) : (
                  <Building2 className="h-4 w-4" aria-hidden="true" />
                )}
                Pack Cabinet — 299 € HT
              </Button>
            </div>
          </div>

          {needsAuth && (
            <Alert>
              <Lock className="h-4 w-4" aria-hidden="true" />
              <AlertTitle>Connexion rapide requise avant le paiement</AlertTitle>
              <AlertDescription className="flex flex-wrap items-center justify-between gap-3">
                <span>
                  Pour rattacher votre Pass à votre entreprise et retrouver vos prochains imports,
                  connectez-vous en 1 clic par lien magique (sans mot de passe).
                </span>
                <Button asChild variant="primary" size="sm">
                  <Link href="/connexion">Me connecter par e-mail</Link>
                </Button>
              </AlertDescription>
            </Alert>
          )}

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
