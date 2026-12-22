"use client";

import { useState } from "react";
import { ChevronDown } from "lucide-react";

import { cn } from "@/lib/utils";

interface FaqItem {
  question: string;
  answer: string;
}

const FAQ_ITEMS: FaqItem[] = [
  {
    question: "Que deviennent mes fichiers clients après l'analyse ?",
    answer:
      "Vos fichiers sont hébergés exclusivement en France (Paris, Scaleway) et supprimés automatiquement au bout de 24 heures. Vous pouvez aussi tout effacer en 1 clic dès que vous avez téléchargé vos résultats. Aucune donnée n'est revendue ni utilisée pour entraîner une IA.",
  },
  {
    question: "Est-ce vraiment gratuit pour tester ? Y a-t-il un abonnement caché ?",
    answer:
      "Oui. Jusqu'à 100 clients, le nettoyage et l'export complet (CSV, Excel et Chorus Pro) sont 100 % gratuits, sans compte ni carte bancaire, avec 1 audit de facture PDF et la validation Factur-X inclus. Au-delà de 100 clients, vous pouvez activer le Pass PME (49 € HT en paiement unique pour des fichiers illimités et 10 audits PDF jusqu'au 31/10/2027) ou le Pack Cabinet (299 € HT sans reconduction).",
  },
  {
    question: "CapFacture est-il une Plateforme Agréée (PA / ex-PDP) ?",
    answer:
      "Non. CapFacture est une Solution Compatible de préparation amont : nous nettoyons vos données clients et auditons vos modèles de factures avant la réforme, mais nous ne transmettons aucune facture à la DGFiP ou au Portail Public de Facturation (PPF).",
  },
  {
    question: "Excel a transformé mes SIRET en « 4,43E+13 » ou supprimé les zéros. Est-ce réparable ?",
    answer:
      "Oui. CapFacture détecte automatiquement les zéros initiaux supprimés par Excel, les problèmes d'encodage (accents cassés) et les SIRET tronqués en notation scientifique, puis vous propose la correspondance officielle issue de la base INSEE / SIRENE.",
  },
  {
    question: "Puis-je obtenir une facture avec TVA pour ma comptabilité ?",
    answer:
      "Oui. Le paiement sécurisé par Stripe gère automatiquement la TVA B2B applicable et vous délivre immédiatement une facture conforme pour votre comptabilité.",
  },
];

export function HomeFaq() {
  const [openIndex, setOpenIndex] = useState<number | null>(0);

  return (
    <section aria-label="Questions fréquentes" className="mx-auto mt-16 max-w-3xl">
      <div className="mb-6 text-center">
        <h2 className="text-2xl font-bold tracking-tight text-slate-900">
          Questions fréquentes
        </h2>
        <p className="mt-1.5 text-sm text-slate-600">
          Tout ce qu&apos;il faut savoir avant d&apos;importer votre premier fichier.
        </p>
      </div>

      <div className="divide-y divide-slate-200 overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-xs">
        {FAQ_ITEMS.map((item, idx) => {
          const isOpen = openIndex === idx;
          return (
            <div key={item.question}>
              <button
                type="button"
                aria-expanded={isOpen}
                onClick={() => setOpenIndex(isOpen ? null : idx)}
                className="flex w-full items-center justify-between gap-4 px-5 py-4 text-left text-sm font-semibold text-slate-900 transition-colors hover:bg-slate-50/70"
              >
                <span>{item.question}</span>
                <ChevronDown
                  className={cn(
                    "h-4 w-4 shrink-0 text-slate-500 transition-transform duration-200",
                    isOpen && "rotate-180 text-blue-700"
                  )}
                  aria-hidden="true"
                />
              </button>
              {isOpen && (
                <div className="px-5 pb-4 text-sm leading-relaxed text-slate-600">
                  {item.answer}
                </div>
              )}
            </div>
          );
        })}
      </div>
    </section>
  );
}
