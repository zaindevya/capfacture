import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Confidentialité & RGPD",
};

export default function ConfidentialitePage() {
  return (
    <div className="mx-auto max-w-3xl space-y-8 px-4 py-12 sm:px-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight text-slate-900">
          Politique de confidentialité &amp; RGPD
        </h1>
        <p className="mt-2 text-sm text-slate-600">
          TiersCheck applique le principe de minimisation des données et une conservation
          strictement éphémère des fichiers importés.
        </p>
      </div>

      <section className="space-y-2 text-sm leading-relaxed text-slate-700">
        <h2 className="text-lg font-semibold text-slate-900">
          1. Hébergement 100 % Union Européenne
        </h2>
        <p>
          Toutes les données traitées par TiersCheck (base PostgreSQL, stockage objet S3, calcul et
          inférence IA) résident exclusivement dans l&apos;Union Européenne (<code>fr-par</code> et{" "}
          <code>europe-west9</code>).
        </p>
      </section>

      <section className="space-y-2 text-sm leading-relaxed text-slate-700">
        <h2 className="text-lg font-semibold text-slate-900">
          2. Purge automatique sous 24 heures (double couche)
        </h2>
        <p>
          Tous les fichiers importés (CSV, Excel, PDF), les lignes extraites, les rapports
          d&apos;audit et les exports générés sont automatiquement et définitivement supprimés{" "}
          <strong>24 heures après leur création</strong> par une double barrière : une tâche
          horaire applicative (base de données + stockage objet) et une règle de cycle de vie S3
          (expiration à 1 jour).
        </p>
        <p>
          Les journaux techniques applicatifs ne contiennent aucune donnée personnelle ou
          commerciale (ni nom de client, ni SIREN/SIRET, ni adresse, ni contenu de fichier).
        </p>
      </section>

      <section className="space-y-2 text-sm leading-relaxed text-slate-700">
        <h2 className="text-lg font-semibold text-slate-900">
          3. Zéro rétention et zéro entraînement IA
        </h2>
        <p>
          L&apos;extraction des mentions de factures PDF s&apos;appuie sur Google Cloud Vertex AI
          hébergé en région européenne (<code>europe-west9</code>, Paris) avec{" "}
          <strong>zéro rétention des données</strong> et{" "}
          <strong>zéro entraînement des modèles</strong> sur vos documents. Les fichiers clients
          CSV/Excel ne sont jamais transmis à un modèle de langage.
        </p>
      </section>

      <section className="space-y-2 text-sm leading-relaxed text-slate-700">
        <h2 className="text-lg font-semibold text-slate-900">4. Liste des sous-traitants</h2>
        <ul className="list-disc space-y-1.5 pl-5">
          <li>
            <strong>Scaleway SAS</strong> (France, <code>fr-par</code>) — Hébergement applicatif,
            base de données et stockage objet S3.
          </li>
          <li>
            <strong>Google Cloud Europe</strong> (<code>europe-west9</code>, Paris) — Extraction
            structurée de factures PDF (Vertex AI, zéro rétention).
          </li>
          <li>
            <strong>Stripe</strong> — Paiement en ligne sécurisé et facturation B2B.
          </li>
          <li>
            <strong>Brevo</strong> (UE) — Envoi des liens de connexion transactionnels (Espace
            Cabinet).
          </li>
          <li>
            <strong>DINUM</strong> (API Recherche d&apos;Entreprises, France) — Enrichissement des
            données publiques SIRENE (données publiques uniquement, cache de 30 jours).
          </li>
        </ul>
      </section>

      <section className="space-y-2 text-sm leading-relaxed text-slate-700">
        <h2 className="text-lg font-semibold text-slate-900">5. Vos droits</h2>
        <p>
          Conformément au RGPD, vous disposez d&apos;un droit d&apos;accès, de rectification et
          d&apos;effacement de vos données de compte (adresse e-mail et logo cabinet) en écrivant à{" "}
          <a href="mailto:contact@tierscheck.fr" className="text-blue-700 hover:underline">
            contact@tierscheck.fr
          </a>
          . Vous pouvez également introduire une réclamation auprès de la CNIL.
        </p>
      </section>
    </div>
  );
}
