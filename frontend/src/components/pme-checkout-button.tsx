"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { Loader2, Sparkles } from "lucide-react";

import { Button } from "@/components/ui/button";
import { ApiError, createCheckoutSession } from "@/lib/api";

export function PmeCheckoutButton() {
  const router = useRouter();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleClick() {
    setError(null);
    setLoading(true);
    try {
      const { checkout_url } = await createCheckoutSession("PME_PASS");
      window.location.href = checkout_url;
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        router.push("/connexion");
        return;
      }
      setError(
        err instanceof ApiError
          ? err.message
          : "Impossible d'initialiser le paiement Stripe. Veuillez réessayer."
      );
      setLoading(false);
    }
  }

  return (
    <div className="space-y-2">
      <Button
        type="button"
        variant="default"
        className="w-full"
        disabled={loading}
        onClick={() => void handleClick()}
      >
        {loading ? (
          <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
        ) : (
          <Sparkles className="h-4 w-4" aria-hidden="true" />
        )}
        {loading ? "Redirection vers Stripe…" : "Activer le Pass PME — 49 € HT"}
      </Button>
      {error && <p className="text-xs font-medium text-red-700">{error}</p>}
    </div>
  );
}
