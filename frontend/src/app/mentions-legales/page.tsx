import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Mentions légales",
};

export default function MentionsLegalesPage() {
  return (
    <div className="mx-auto max-w-3xl space-y-8 px-4 py-12 sm:px-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight text-slate-900">Mentions légales</h1>
        <p className="mt-2 text-sm text-slate-600">
          Conformément aux dispositions de la loi n° 2004-575 du 21 juin 2004 pour la confiance
          dans l&apos;économie numérique (LCEN).
        </p>
      </div>

      <section className="space-y-2 text-sm leading-relaxed text-slate-700">
        <h2 className="text-lg font-semibold text-slate-900">1. Éditeur du service</h2>
        <p>
          Le site <strong>CapFacture</strong> est édité par :{" "}
          <span className="rounded bg-amber-100 px-1.5 py-0.5 font-mono text-xs text-amber-900">
            [À COMPLÉTER AVANT MISE EN LIGNE — Raison sociale / Forme juridique]
          </span>
        </p>
        <p>
          SIREN / SIRET :{" "}
          <span className="rounded bg-amber-100 px-1.5 py-0.5 font-mono text-xs text-amber-900">
            [À COMPLÉTER AVANT MISE EN LIGNE]
          </span>
        </p>
        <p>
          Siège social :{" "}
          <span className="rounded bg-amber-100 px-1.5 py-0.5 font-mono text-xs text-amber-900">
            [À COMPLÉTER AVANT MISE EN LIGNE — Adresse complète]
          </span>
        </p>
        <p>
          Directeur de la publication :{" "}
          <span className="rounded bg-amber-100 px-1.5 py-0.5 font-mono text-xs text-amber-900">
            [À COMPLÉTER AVANT MISE EN LIGNE — Nom et prénom]
          </span>
        </p>
        <p>Contact : contact@capfacture.fr</p>
      </section>

      <section className="space-y-2 text-sm leading-relaxed text-slate-700">
        <h2 className="text-lg font-semibold text-slate-900">2. Hébergement</h2>
        <p>
          L&apos;ensemble de l&apos;infrastructure applicative, des bases de données et du stockage
          objet est hébergé exclusivement dans l&apos;Union Européenne (France, région{" "}
          <code>fr-par</code>) par :
        </p>
        <p>
          <strong>Scaleway SAS</strong> — 8 rue de la Ville l&apos;Évêque, 75008 Paris, France
          (RCS Paris 433 115 904).
        </p>
      </section>

      <section className="space-y-2 rounded-xl border border-slate-200 bg-white p-5 text-sm leading-relaxed text-slate-700">
        <h2 className="text-lg font-semibold text-slate-900">
          3. Nature du service (Solution Compatible non-PA)
        </h2>
        <p>
          CapFacture est une <strong>Solution Compatible de pré-contrôle</strong> destinée à la
          préparation des référentiels clients et des modèles de factures en amont de la réforme de
          la facturation électronique 2026–2027. CapFacture <strong>n&apos;est pas</strong> une
          Plateforme Agréée (PA / ex-PDP), ne se connecte pas aux API PA (AFNOR XP Z12-013), ne
          transmet aucune facture à la DGFiP ou au Portail Public de Facturation (PPF) et
          n&apos;effectue aucun e-reporting.
        </p>
      </section>
    </div>
  );
}
