import type { Metadata } from "next";

import { FacturXClient } from "@/components/facturx/facturx-client";

export const metadata: Metadata = {
  title: "Validateur & générateur Factur-X 1.10",
};

export default function FacturXPage() {
  return (
    <div>
      <section className="hero-surface border-b border-slate-200/70 px-4 pb-10 pt-10 sm:px-6 sm:pb-12 sm:pt-14">
        <div className="mx-auto max-w-3xl text-center">
          <span className="inline-flex items-center gap-1.5 rounded-full border border-blue-200 bg-blue-50 px-3.5 py-1 text-xs font-semibold text-blue-800">
            Factur-X 1.10 · Profil EN 16931 &amp; BR-FR-CTC
          </span>
          <h1 className="mt-4 text-3xl font-extrabold tracking-tight text-slate-900 sm:text-4xl">
            Générez et validez vos factures Factur-X 1.10.
          </h1>
          <p className="mt-3 text-base leading-relaxed text-slate-600 sm:text-lg">
            Vérifiez en 3 étapes que vos factures électroniques sont prêtes pour votre Plateforme
            Agréée, ou générez un spécimen conforme prêt pour vos tests.
          </p>
        </div>
      </section>

      <section className="mx-auto max-w-5xl px-4 py-8 sm:px-6">
        <FacturXClient />
      </section>
    </div>
  );
}
