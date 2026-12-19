import Link from "next/link";
import { Building2, Check, FileSpreadsheet, Lock, Sparkles } from "lucide-react";

import { CabinetCheckoutButton } from "@/components/cabinet-checkout-button";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";

export default function TarifsPage() {
  return (
    <div className="mx-auto max-w-6xl px-4 py-12 sm:px-6">
      <div className="mx-auto max-w-2xl text-center">
        <Badge variant="default" className="mb-3">
          Tarification B2B transparente · Sans abonnement caché
        </Badge>
        <h1 className="text-3xl font-bold tracking-tight text-slate-900 sm:text-4xl">
          Préparez votre conformité 2027 à coût maîtrisé
        </h1>
        <p className="mt-3 text-base text-slate-600">
          Testez gratuitement sur 15 lignes et 1 facture PDF, puis débloquez vos fichiers à
          l&apos;acte ou équipez votre cabinet d&apos;expertise comptable jusqu&apos;au 31 octobre
          2027.
        </p>
      </div>

      <div className="mt-10 grid gap-6 lg:grid-cols-3">
        {/* Aperçu gratuit */}
        <Card className="flex flex-col">
          <CardHeader>
            <div className="mb-2 flex h-10 w-10 items-center justify-center rounded-lg bg-slate-100 text-slate-700">
              <Sparkles className="h-5 w-5" aria-hidden="true" />
            </div>
            <CardTitle className="text-xl">Aperçu gratuit</CardTitle>
            <CardDescription>Pour tester la qualité de vos données avant tout paiement.</CardDescription>
            <div className="pt-3">
              <span className="text-3xl font-bold text-slate-900">0 €</span>
              <span className="ml-1.5 text-sm text-slate-600">sans compte</span>
            </div>
          </CardHeader>
          <CardContent className="flex flex-1 flex-col justify-between space-y-6">
            <ul className="space-y-2.5 text-sm text-slate-700">
              <li className="flex items-start gap-2">
                <Check className="mt-0.5 h-4 w-4 shrink-0 text-emerald-700" aria-hidden="true" />
                <span>Contrôles locaux sur 100 % des lignes (Luhn, La Poste, TVA)</span>
              </li>
              <li className="flex items-start gap-2">
                <Check className="mt-0.5 h-4 w-4 shrink-0 text-emerald-700" aria-hidden="true" />
                <span>Enrichissement SIRENE sur les 15 premières lignes</span>
              </li>
              <li className="flex items-start gap-2">
                <Check className="mt-0.5 h-4 w-4 shrink-0 text-emerald-700" aria-hidden="true" />
                <span>1 audit complet de facture PDF (mentions 2027)</span>
              </li>
              <li className="flex items-start gap-2">
                <Check className="mt-0.5 h-4 w-4 shrink-0 text-emerald-700" aria-hidden="true" />
                <span>Validation et génération Factur-X 1.10</span>
              </li>
            </ul>
            <Button asChild variant="outline" className="w-full">
              <Link href="/">Tester un fichier gratuitement</Link>
            </Button>
          </CardContent>
        </Card>

        {/* Déblocage Fichier TPE/PME */}
        <Card className="flex flex-col border-blue-200 shadow-sm">
          <CardHeader>
            <div className="mb-2 flex h-10 w-10 items-center justify-center rounded-lg bg-blue-50 text-blue-700">
              <FileSpreadsheet className="h-5 w-5" aria-hidden="true" />
            </div>
            <CardTitle className="text-xl">Déblocage Fichier TPE/PME</CardTitle>
            <CardDescription>Paiement unique à l&apos;acte, par fichier importé.</CardDescription>
            <div className="pt-3">
              <span className="text-3xl font-bold text-slate-900">79 € HT</span>
              <span className="ml-1.5 text-sm text-slate-600">/ fichier</span>
            </div>
          </CardHeader>
          <CardContent className="flex flex-1 flex-col justify-between space-y-6">
            <ul className="space-y-2.5 text-sm text-slate-700">
              <li className="flex items-start gap-2">
                <Check className="mt-0.5 h-4 w-4 shrink-0 text-emerald-700" aria-hidden="true" />
                <span>Enrichissement SIRENE complet (lignes 16 à N, jusqu&apos;à 25 Mo)</span>
              </li>
              <li className="flex items-start gap-2">
                <Check className="mt-0.5 h-4 w-4 shrink-0 text-emerald-700" aria-hidden="true" />
                <span>Export complet CSV et Excel (.xlsx) nettoyé</span>
              </li>
              <li className="flex items-start gap-2">
                <Check className="mt-0.5 h-4 w-4 shrink-0 text-emerald-700" aria-hidden="true" />
                <span>Pont Annuaire PPF : lots .txt Chorus Pro (≤ 5 000 SIREN / ≤ 900 Ko)</span>
              </li>
              <li className="flex items-start gap-2">
                <Check className="mt-0.5 h-4 w-4 shrink-0 text-emerald-700" aria-hidden="true" />
                <span>Réimportation des statuts PA depuis Chorus Pro</span>
              </li>
            </ul>
            <Button asChild variant="primary" className="w-full">
              <Link href="/">Importer un fichier à nettoyer</Link>
            </Button>
          </CardContent>
        </Card>

        {/* Pack Cabinet */}
        <Card className="flex flex-col border-slate-900 bg-slate-50/50 shadow-sm">
          <CardHeader>
            <div className="mb-2 flex items-center justify-between">
              <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-slate-900 text-white">
                <Building2 className="h-5 w-5" aria-hidden="true" />
              </div>
              <Badge variant="success">Valable jusqu&apos;au 31/10/2027</Badge>
            </div>
            <CardTitle className="text-xl">Pack Cabinet</CardTitle>
            <CardDescription>
              Pour les cabinets d&apos;expertise comptable accompagnant leurs clients.
            </CardDescription>
            <div className="pt-3">
              <span className="text-3xl font-bold text-slate-900">299 € HT</span>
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
                <span>Déblocage illimité de tous les fichiers CSV/Excel</span>
              </li>
              <li className="flex items-start gap-2">
                <Check className="mt-0.5 h-4 w-4 shrink-0 text-emerald-700" aria-hidden="true" />
                <span>Audits PDF illimités en marque blanche avec logo du cabinet</span>
              </li>
              <li className="flex items-start gap-2">
                <Check className="mt-0.5 h-4 w-4 shrink-0 text-emerald-700" aria-hidden="true" />
                <span>Accès sans abonnement jusqu&apos;au 31 octobre 2027</span>
              </li>
            </ul>
            <CabinetCheckoutButton />
          </CardContent>
        </Card>
      </div>

      <div className="mt-10 rounded-xl border border-slate-200 bg-white p-5 text-center text-xs leading-relaxed text-slate-600">
        <p className="flex items-center justify-center gap-1.5 font-medium text-slate-800">
          <Lock className="h-3.5 w-3.5 text-emerald-700" aria-hidden="true" />
          Hébergement 100 % Union Européenne · Purge automatique sous 24h · Paiement sécurisé Stripe
          (TVA B2B gérée automatiquement)
        </p>
        <p className="mt-1">
          CapFacture est une Solution Compatible de pré-contrôle. Ce service n&apos;est pas une
          Plateforme Agréée (PA) et ne transmet aucune facture à la DGFiP ou au PPF.
        </p>
      </div>
    </div>
  );
}
