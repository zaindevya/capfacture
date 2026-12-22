import Link from "next/link";
import { ArrowRight, Building2, Check, Store } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";

export function AudienceSplit() {
  return (
    <section
      aria-label="Offres TPE/PME et Cabinets comptables"
      className="mx-auto mt-16 max-w-5xl"
    >
      <div className="mb-6 text-center">
        <p className="text-xs font-semibold uppercase tracking-wider text-blue-700">
          Adapté à votre taille
        </p>
        <h2 className="mt-1.5 text-2xl font-bold tracking-tight text-slate-900">
          Une réponse claire pour les TPE/PME et les cabinets
        </h2>
      </div>

      <div className="grid grid-cols-1 gap-6 md:grid-cols-2">
        {/* TPE / PME */}
        <div className="flex flex-col justify-between rounded-2xl border border-slate-200 bg-white p-6 shadow-xs">
          <div>
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-blue-50 text-blue-700 ring-1 ring-blue-100">
                <Store className="h-5 w-5" aria-hidden="true" />
              </div>
              <Badge variant="default">Sans abonnement</Badge>
            </div>
            <h3 className="mt-4 text-xl font-bold text-slate-900">TPE &amp; PME</h3>
            <p className="mt-1.5 text-sm leading-relaxed text-slate-600">
              Gratuit jusqu&apos;à 100&nbsp;clients sans compte, ou{" "}
              <strong className="font-semibold text-slate-900">Pass PME fixe à 49&nbsp;€&nbsp;HT</strong>{" "}
              en paiement unique jusqu&apos;au 31/10/2027.
            </p>
            <ul className="mt-4 space-y-2 text-sm text-slate-700">
              <li className="flex items-start gap-2">
                <Check className="mt-0.5 h-4 w-4 shrink-0 text-emerald-700" aria-hidden="true" />
                <span>Nettoyage complet &amp; export Chorus Pro ≤&nbsp;100&nbsp;clients à 0&nbsp;€</span>
              </li>
              <li className="flex items-start gap-2">
                <Check className="mt-0.5 h-4 w-4 shrink-0 text-emerald-700" aria-hidden="true" />
                <span>Fichiers illimités et 10 audits de factures PDF avec le Pass PME</span>
              </li>
              <li className="flex items-start gap-2">
                <Check className="mt-0.5 h-4 w-4 shrink-0 text-emerald-700" aria-hidden="true" />
                <span>Validation et génération de spécimens Factur-X 1.10 incluses</span>
              </li>
              <li className="flex items-start gap-2">
                <Check className="mt-0.5 h-4 w-4 shrink-0 text-emerald-700" aria-hidden="true" />
                <span>Prix fixe, jamais facturé à la ligne</span>
              </li>
            </ul>
          </div>

          <div className="mt-6 flex flex-wrap items-center gap-3">
            <Button asChild variant="primary">
              <a href="#importer-fichier">
                Tester gratuitement
                <ArrowRight className="h-4 w-4" aria-hidden="true" />
              </a>
            </Button>
            <Link
              href="/tarifs"
              className="text-sm font-semibold text-blue-700 hover:text-blue-800 hover:underline"
            >
              Voir le détail des tarifs
            </Link>
          </div>
        </div>

        {/* Cabinets comptables */}
        <div className="flex flex-col justify-between rounded-2xl border border-slate-900/15 bg-slate-900 p-6 text-white shadow-md">
          <div>
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-white/10 text-blue-300 ring-1 ring-white/15">
                <Building2 className="h-5 w-5" aria-hidden="true" />
              </div>
              <span className="inline-flex items-center rounded-full bg-white/10 px-2.5 py-0.5 text-xs font-semibold text-blue-200 ring-1 ring-white/15">
                Multi-dossiers
              </span>
            </div>
            <h3 className="mt-4 text-xl font-bold text-white">
              Cabinets d&apos;expertise comptable
            </h3>
            <p className="mt-1.5 text-sm leading-relaxed text-slate-300">
              <strong className="font-semibold text-white">Pack Cabinet 299&nbsp;€&nbsp;HT</strong>{" "}
              (paiement unique sans reconduction) pour industrialiser la préparation de tout votre
              portefeuille client.
            </p>
            <ul className="mt-4 space-y-2 text-sm text-slate-200">
              <li className="flex items-start gap-2">
                <Check className="mt-0.5 h-4 w-4 shrink-0 text-emerald-400" aria-hidden="true" />
                <span>Dossiers clients isolés et illimités avec suivi par dossier</span>
              </li>
              <li className="flex items-start gap-2">
                <Check className="mt-0.5 h-4 w-4 shrink-0 text-emerald-400" aria-hidden="true" />
                <span>Rapports d&apos;audit PDF en marque blanche avec le logo du cabinet</span>
              </li>
              <li className="flex items-start gap-2">
                <Check className="mt-0.5 h-4 w-4 shrink-0 text-emerald-400" aria-hidden="true" />
                <span>Exports Annuaire PPF Chorus Pro illimités pour vos équipes</span>
              </li>
              <li className="flex items-start gap-2">
                <Check className="mt-0.5 h-4 w-4 shrink-0 text-emerald-400" aria-hidden="true" />
                <span>
                  <strong className="text-white">Export prêt pour votre PA</strong> : formats Pennylane,
                  Tiime et Sage/Cegid, sans connexion à une PA
                </span>
              </li>
              <li className="flex items-start gap-2">
                <Check className="mt-0.5 h-4 w-4 shrink-0 text-emerald-400" aria-hidden="true" />
                <span>
                  <strong className="text-white">Prix fixe, jamais facturé à la ligne</strong>, quel que
                  soit le nombre de clients
                </span>
              </li>
            </ul>
          </div>

          <div className="mt-6 flex flex-wrap items-center gap-3">
            <Button asChild className="bg-white text-slate-900 hover:bg-slate-100">
              <Link href="/cabinet">
                Ouvrir l&apos;Espace Cabinet
                <ArrowRight className="h-4 w-4" aria-hidden="true" />
              </Link>
            </Button>
            <Link
              href="/tarifs"
              className="text-sm font-semibold text-blue-200 hover:text-white hover:underline"
            >
              Voir le Pack Cabinet
            </Link>
          </div>
        </div>
      </div>
    </section>
  );
}
