"use client";

import { Suspense, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { AlertCircle, Loader2 } from "lucide-react";

import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { ApiError, verifyMagicLink } from "@/lib/api";

function VerifyContent() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const token = searchParams.get("token");
  const calledRef = useRef(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!token || calledRef.current) return;
    calledRef.current = true;

    verifyMagicLink(token)
      .then(() => {
        router.replace("/cabinet");
      })
      .catch((err: unknown) => {
        if (err instanceof ApiError) {
          setError(err.message);
        } else {
          setError("Impossible de vérifier ce lien de connexion.");
        }
      });
  }, [router, token]);

  const displayError = !token ? "Lien de connexion incomplet ou manquant." : error;

  if (displayError) {
    return (
      <div className="space-y-4">
        <Alert variant="destructive">
          <AlertCircle className="h-4 w-4" aria-hidden="true" />
          <AlertTitle>Connexion impossible</AlertTitle>
          <AlertDescription>{displayError}</AlertDescription>
        </Alert>
        <Button asChild variant="outline" className="w-full">
          <Link href="/connexion">Demander un nouveau lien</Link>
        </Button>
      </div>
    );
  }

  return (
    <div className="flex items-center gap-3 text-sm text-slate-700">
      <Loader2 className="h-5 w-5 animate-spin text-blue-700" aria-hidden="true" />
      <span>Vérification de votre lien de connexion en cours…</span>
    </div>
  );
}

export default function VerifyMagicLinkPage() {
  return (
    <div className="mx-auto max-w-md px-4 py-12 sm:px-6">
      <Card>
        <CardHeader>
          <CardTitle className="text-lg">Connexion — Pass PME &amp; Espace Cabinet</CardTitle>
        </CardHeader>
        <CardContent>
          <Suspense
            fallback={
              <div className="flex items-center gap-3 text-sm text-slate-700">
                <Loader2 className="h-5 w-5 animate-spin text-blue-700" aria-hidden="true" />
                <span>Chargement…</span>
              </div>
            }
          >
            <VerifyContent />
          </Suspense>
        </CardContent>
      </Card>
    </div>
  );
}
