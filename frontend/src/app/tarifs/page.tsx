import type { Metadata } from "next";
import Link from "next/link";
import { Building2, Check, FileSpreadsheet, Lock, Sparkles } from "lucide-react";

import { CabinetCheckoutButton } from "@/components/cabinet-checkout-button";
import { PmeCheckoutButton } from "@/components/pme-checkout-button";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";

export const metadata: Metadata = {
  title: "Tarifs — Gratuit TPE, Pass PME & Pack Cabinet",
};

export default function TarifsPage() {
  return (
    <div className="mx-auto max-w-6xl px-4 py-12 sm:px-6">
      <div className="mx-auto max-w-2xl text-center">
        <Badge variant="default" className="mb-3">
          Tarification B2B transparente · Sans abonnement caché
        </Badge>
        <h1 className="text-3xl font-extrabold tracking-tight text-slate-900 sm:text-4xl">
          Préparez votre conformité 2027 à coût maîtrisé
        </h1>
        <p className="mt-3 text-base text-slate-600">
          Gratuit jusqu&apos;à 100&nbsp;clients pour les TPE, puis un paiement unique sans
          abonnement pour votre PME ou votre cabinet d&apos;expertise comptable jusqu&apos;au{" "}
          31&nbsp;octobre&nbsp;2027.
        </p>
      </div>

      <div className="mx-auto mt-8 grid max-w-3xl gap-3 sm:grid-cols-2">
        <div className="rounded-xl border border-blue-200 bg-blue-50/60 p-4 text-sm text-slate-800">
          <p className="font-semibold text-blue-900">
            Export prêt pour votre PA (Pennylane, Tiime, Sage/Cegid)
          </p>
          <p className="mt-1 text-xs text-slate-600">
            Votre PA gère la facturation : nous nettoyons votre Excel sale <em>avant</em> l&apos;import,
            pour chaque outil de vos clients. Mise en forme locale, aucune transmission.
          </p>
        </div>
        <div className="rounded-xl border border-blue-200 bg-blue-50/60 p-4 text-sm text-slate-800">
          <p className="font-semibold text-blue-900">Prix fixe, jamais facturé à la ligne</p>
          <p className="mt-1 text-xs text-slate-600">
            49&nbsp;€ ou 299&nbsp;€ HT en paiement unique, sans crédits ni surcoût par ligne nettoyée.
          </p>
        </div>
      </div>

      <div className="mt-10 grid gap-6 lg:grid-cols-3">
        {/* Gratuit TPE */}
        <Card className="flex flex-col border-slate-200 bg-white">
          <CardHeader>
            <div className="mb-2 flex h-10 w-10 items-center justify-center rounded-lg bg-slate-100 text-slate-700">
              <Sparkles className="h-5 w-5" aria-hidden="true" />
            </div>
            <CardTitle className="text-xl">Gratuit TPE</CardTitle>
            <CardDescription>
              Nettoyage complet et export pour les TPE et commerces locaux.
            </CardDescription>
            <div className="pt-3">
              <span className="tabular-nums text-3xl font-bold text-slate-900">0&nbsp;€</span>
              <span className="ml-1.5 text-sm text-slate-600">sans compte</span>
            </div>
          </CardHeader>
          <CardContent className="flex flex-1 flex-col justify-between space-y-6">
            <ul className="space-y-2.5 text-sm text-slate-700">
              <li className="flex items-start gap-2">
                <Check className="mt-0.5 h-4 w-4 shrink-0 text-emerald-700" aria-hidden="true" />
                <span>
                  Nettoyage complet + export CSV/Excel &amp; Chorus Pro jusqu&apos;à{" "}
                  <strong>100&nbsp;clients</strong>
                </span>
              </li>
              <li className="flex items-start gap-2">
                <Check className="mt-0.5 h-4 w-4 shrink-0 text-emerald-700" aria-hidden="true" />
                <span>Contrôles locaux sur 100&nbsp;% des lignes (Luhn, La Poste, TVA)</span>
              </li>
              <li className="flex items-start gap-2">
                <Check className="mt-0.5 h-4 w-4 shrink-0 text-emerald-700" aria-hidden="true" />
                <span>1&nbsp;audit PDF 2027 (mentions obligatoires)</span>
              </li>
              <li className="flex items-start gap-2">
                <Check className="mt-0.5 h-4 w-4 shrink-0 text-emerald-700" aria-hidden="true" />
                <span>Validation et génération Factur-X 1.10</span>
              </li>
            </ul>
            <Button asChild variant="outline" className="w-full">
              <Link href="/">Tester gratuitement (≤ 100 clients)</Link>
            </Button>
          </CardContent>
        </Card>

        {/* Pass PME */}
        <Card className="flex flex-col border-slate-200 bg-white">
          <CardHeader>
            <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
              <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-slate-100 text-slate-800">
                <FileSpreadsheet className="h-5 w-5" aria-hidden="true" />
              </div>
              <Badge variant="default">Jusqu&apos;au 31/10/2027</Badge>
            </div>
            <CardTitle className="text-xl">Pass PME</CardTitle>
            <CardDescription>
              Paiement unique pour 1 entreprise, sans abonnement.
            </CardDescription>
            <div className="pt-3">
              <span className="tabular-nums text-3xl font-bold text-slate-900">49&nbsp;€&nbsp;HT</span>
              <span className="ml-1.5 text-sm text-slate-600">paiement unique</span>
            </div>
          </CardHeader>
          <CardContent className="flex flex-1 flex-col justify-between space-y-6">
            <ul className="space-y-2.5 text-sm text-slate-700">
              <li className="flex items-start gap-2">
                <Check className="mt-0.5 h-4 w-4 shrink-0 text-emerald-700" aria-hidden="true" />
                <span>
                  <strong>Fichiers clients illimités</strong> (jusqu&apos;à 25&nbsp;Mo,
                  ré-imports inclus)
                </span>
              </li>
              <li className="flex items-start gap-2">
                <Check className="mt-0.5 h-4 w-4 shrink-0 text-emerald-700" aria-hidden="true" />
                <span>
                  Pont Annuaire Chorus Pro illimité (.txt ≤&nbsp;5&nbsp;000&nbsp;SIREN /
                  ≤&nbsp;900&nbsp;Ko)
                </span>
              </li>
              <li className="flex items-start gap-2">
                <Check className="mt-0.5 h-4 w-4 shrink-0 text-emerald-700" aria-hidden="true" />
                <span>
                  <strong>10&nbsp;audits de factures PDF</strong> inclus (mentions 2027)
                </span>
              </li>
              <li className="flex items-start gap-2">
                <Check className="mt-0.5 h-4 w-4 shrink-0 text-emerald-700" aria-hidden="true" />
                <span>Valable jusqu&apos;au 31&nbsp;octobre&nbsp;2027 pour 1 entreprise</span>
              </li>
            </ul>
            <PmeCheckoutButton />
          </CardContent>
        </Card>

        {/* Pack Cabinet (single highlighted plan) */}
        <Card className="flex flex-col border-blue-600 bg-gradient-to-b from-blue-50/40 to-white shadow-md ring-2 ring-blue-600/15">
          <CardHeader>
            <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
              <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-blue-700 text-white">
                <Building2 className="h-5 w-5" aria-hidden="true" />
              </div>
              <Badge variant="info">Recommandé cabinets · Jusqu&apos;au 31/10/2027</Badge>
            </div>
            <CardTitle className="text-xl">Pack Cabinet</CardTitle>
            <CardDescription>
              Pour les cabinets d&apos;expertise comptable accompagnant leurs clients.
            </CardDescription>
            <div className="pt-3">
              <span className="tabular-nums text-3xl font-bold text-slate-900">299&nbsp;€&nbsp;HT</span>
              <span className="ml-1.5 text-sm text-slate-600">paiement unique</span>
            </div>
          </CardHeader>
          <CardContent className="flex flex-1 flex-col justify-between space-y-6">
            <ul className="space-y-2.5 text-sm text-slate-700">
              <li className="flex items-start gap-2">
                <Check className="mt-0.5 h-4 w-4 shrink-0 text-emerald-700" aria-hidden="true" />
                <span>Dossiers clients isolés illimités</span>
              </li>
              <li className="flex items-start gap-2">
                <Check className="mt-0.5 h-4 w-4 shrink-0 text-emerald-700" aria-hidden="true" />
                <span>Exports prêts pour Pennylane, Tiime et Sage/Cegid</span>
              </li>
              <li className="flex items-start gap-2">
                <Check className="mt-0.5 h-4 w-4 shrink-0 text-emerald-700" aria-hidden="true" />
                <span>Déblocage illimité de tous les fichiers CSV/Excel</span>
              </li>
              <li className="flex items-start gap-2">
                <Check className="mt-0.5 h-4 w-4 shrink-0 text-emerald-700" aria-hidden="true" />
                <span>Audits PDF illimités en marque blanche avec logo du cabinet</span>
              </li>
              <li className="flex items-start gap-2">
                <Check className="mt-0.5 h-4 w-4 shrink-0 text-emerald-700" aria-hidden="true" />
                <span>Accès sans abonnement jusqu&apos;au 31&nbsp;octobre&nbsp;2027</span>
              </li>
            </ul>
            <CabinetCheckoutButton />
          </CardContent>
        </Card>
      </div>

      <div className="mt-10 rounded-xl border border-slate-200 bg-white p-5 text-center text-xs leading-relaxed text-slate-600">
        <p className="flex items-center justify-center gap-1.5 font-medium text-slate-800">
          <Lock className="h-3.5 w-3.5 text-emerald-700" aria-hidden="true" />
          Hébergement 100&nbsp;% Union Européenne · Purge automatique sous 24h · Paiement sécurisé
          Stripe (TVA B2B gérée automatiquement)
        </p>
        <p className="mt-1.5">
          Une question avant de commander ? Écrivez-nous à{" "}
          <a href="mailto:contact@tierscheck.fr" className="font-medium text-blue-700 hover:underline">
            contact@tierscheck.fr
          </a>
          .
        </p>
      </div>
    </div>
  );
}
