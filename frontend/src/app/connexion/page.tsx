"use client";

import { useState } from "react";
import Link from "next/link";
import { AlertCircle, CheckCircle2, Loader2, Mail } from "lucide-react";

import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { ApiError, requestMagicLink } from "@/lib/api";

export default function ConnexionPage() {
  const [email, setEmail] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [sentMessage, setSentMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setError(null);
    setSentMessage(null);

    if (!email.trim()) {
      setError("Veuillez saisir votre adresse e-mail professionnelle.");
      return;
    }

    setIsSubmitting(true);
    try {
      const res = await requestMagicLink(email.trim());
      setSentMessage(res.message);
    } catch (err) {
      if (err instanceof ApiError) {
        setError(err.message);
      } else {
        setError("Impossible de joindre le serveur. Vérifiez votre connexion et réessayez.");
      }
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <div className="mx-auto max-w-md px-4 py-12 sm:px-6">
      <Card>
        <CardHeader>
          <CardTitle className="text-xl">Connexion — Pass PME &amp; Espace Cabinet</CardTitle>
          <CardDescription>
            Connexion sans mot de passe par lien magique (valable 15 minutes).
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <form onSubmit={handleSubmit} className="space-y-4">
            <div className="space-y-1.5">
              <label htmlFor="email" className="block text-sm font-medium text-slate-900">
                Adresse e-mail professionnelle
              </label>
              <input
                id="email"
                type="email"
                autoComplete="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="contact@cabinet-exemple.fr"
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 placeholder:text-slate-400 focus:border-blue-700 focus:outline-none focus:ring-2 focus:ring-blue-700/20"
              />
            </div>

            <Button type="submit" variant="primary" className="w-full" disabled={isSubmitting}>
              {isSubmitting ? (
                <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
              ) : (
                <Mail className="h-4 w-4" aria-hidden="true" />
              )}
              {isSubmitting ? "Envoi en cours…" : "Recevoir mon lien de connexion"}
            </Button>
          </form>

          {sentMessage && (
            <Alert>
              <CheckCircle2 className="h-4 w-4 text-emerald-700" aria-hidden="true" />
              <AlertTitle>Lien envoyé</AlertTitle>
              <AlertDescription>{sentMessage}</AlertDescription>
            </Alert>
          )}

          {error && (
            <Alert variant="destructive">
              <AlertCircle className="h-4 w-4" aria-hidden="true" />
              <AlertTitle>Erreur</AlertTitle>
              <AlertDescription>{error}</AlertDescription>
            </Alert>
          )}

          <p className="border-t border-slate-200 pt-4 text-xs text-slate-600">
            Vous êtes une TPE ou PME ?{" "}
            <Link href="/" className="font-medium text-blue-700 underline underline-offset-2">
              Lancez une analyse directement sans créer de compte.
            </Link>
          </p>
        </CardContent>
      </Card>
    </div>
  );
}
