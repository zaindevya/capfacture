import { FacturXClient } from "@/components/facturx/facturx-client";

export default function FacturXPage() {
  return (
    <div className="mx-auto max-w-5xl px-4 py-10 sm:px-6 sm:py-14">
      <section className="mx-auto max-w-3xl text-center">
        <span className="inline-flex items-center gap-1.5 rounded-full border border-blue-200 bg-blue-50 px-3 py-1 text-xs font-semibold text-blue-800">
          Factur-X 1.10 · Profil EN 16931 &amp; BR-FR-CTC
        </span>
        <h1 className="mt-4 text-3xl font-bold tracking-tight text-slate-900 sm:text-4xl">
          Générez et validez vos factures Factur-X 1.10.
        </h1>
        <p className="mt-3 text-base leading-relaxed text-slate-600 sm:text-lg">
          Contrôlez vos PDF/A-3 et XML CII en 3 étapes (conteneur, schéma XSD et règles métier
          françaises) ou générez un spécimen conforme prêt pour vos tests.
        </p>
      </section>

      <section className="mt-8">
        <FacturXClient />
      </section>
    </div>
  );
}
