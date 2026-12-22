import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "CGU / CGV B2B",
};

export default function CguCgvPage() {
  return (
    <div className="mx-auto max-w-3xl space-y-8 px-4 py-12 sm:px-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight text-slate-900">
          Conditions Générales d&apos;Utilisation et de Vente (CGU / CGV B2B)
        </h1>
        <p className="mt-2 text-sm text-slate-600">
          Applicables exclusivement aux professionnels (entreprises, TPE/PME et cabinets
          d&apos;expertise comptable).
        </p>
      </div>

      <section className="space-y-2 text-sm leading-relaxed text-slate-700">
        <h2 className="text-lg font-semibold text-slate-900">1. Objet et périmètre non-PA</h2>
        <p>
          TiersCheck fournit des outils logiciels de pré-contrôle en ligne : nettoyage et
          enrichissement SIRENE de fichiers clients, préparation de lots Annuaire PPF (Chorus Pro),
          audit des mentions obligatoires sur modèles de factures PDF et validation/génération
          Factur-X 1.10.
        </p>
        <p>
          TiersCheck agit exclusivement en tant que <strong>Solution Compatible</strong> amont et{" "}
          <strong>n&apos;est pas une Plateforme Agréée (PA)</strong>. Le client demeure seul
          responsable de la transmission de ses factures via la PA de son choix.
        </p>
      </section>

      <section className="space-y-2 text-sm leading-relaxed text-slate-700">
        <h2 className="text-lg font-semibold text-slate-900">2. Tarifs et paiement unique</h2>
        <ul className="list-disc space-y-1.5 pl-5">
          <li>
            <strong>Gratuit TPE :</strong> 0 € sans compte jusqu&apos;à 100 clients par fichier
            (nettoyage complet, export CSV/Excel et Chorus Pro), 1 audit PDF et validation/génération
            Factur-X 1.10.
          </li>
          <li>
            <strong>Pass PME :</strong> 49 € HT (paiement unique sans reconduction tacite,
            valable jusqu&apos;au 31 octobre 2027 pour une entreprise, incluant fichiers clients
            illimités et 10 audits PDF).
          </li>
          <li>
            <strong>Pack Cabinet :</strong> 299 € HT (paiement unique sans reconduction tacite,
            valable jusqu&apos;au 31 octobre 2027, incluant dossiers clients illimités et audits PDF
            illimités en marque blanche).
          </li>
        </ul>
        <p>
          Les paiements sont traités par Stripe. La TVA applicable est calculée automatiquement
          selon le statut fiscal B2B du client.
        </p>
      </section>

      <section className="space-y-2 text-sm leading-relaxed text-slate-700">
        <h2 className="text-lg font-semibold text-slate-900">3. Responsabilité</h2>
        <p>
          TiersCheck fournit une aide technique et réglementaire au pré-contrôle sur la base des
          référentiels publics (DINUM SIRENE, CGI, spécifications Factur-X). Les résultats ne
          constituent pas un conseil juridique ou fiscal et ne se substituent pas à la validation
          finale par votre expert-comptable ou votre Plateforme Agréée.
        </p>
      </section>

      <section className="space-y-2 text-sm leading-relaxed text-slate-700">
        <h2 className="text-lg font-semibold text-slate-900">4. Droit applicable</h2>
        <p>
          Les présentes CGU/CGV sont régies par le droit français. Tout litige relève de la
          compétence des tribunaux français compétents.
        </p>
      </section>
    </div>
  );
}
