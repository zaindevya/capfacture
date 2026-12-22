import { Check, Minus, X } from "lucide-react";

type CellKind = "yes" | "partial" | "no";

interface MatrixCell {
  kind: CellKind;
  label: string;
}

interface MatrixRow {
  criterion: string;
  tiersCheck: MatrixCell;
  excel: MatrixCell;
  facturxOnly: MatrixCell;
  paEditors: MatrixCell;
  manualAudit: MatrixCell;
}

const ROWS: MatrixRow[] = [
  {
    criterion: "Réparation erreurs Excel (zéro initial, 4,43E+13)",
    tiersCheck: { kind: "yes", label: "Automatique" },
    excel: { kind: "no", label: "Manuel" },
    facturxOnly: { kind: "no", label: "Non" },
    paEditors: { kind: "partial", label: "Limité" },
    manualAudit: { kind: "partial", label: "Sur devis" },
  },
  {
    criterion: "Contrôle INSEE/SIRENE + entreprises fermées",
    tiersCheck: { kind: "yes", label: "En lot" },
    excel: { kind: "no", label: "1 par 1" },
    facturxOnly: { kind: "no", label: "Non" },
    paEditors: { kind: "partial", label: "Selon offre" },
    manualAudit: { kind: "yes", label: "Oui" },
  },
  {
    criterion: "Pont lots Annuaire PPF Chorus Pro (< 1 Mo)",
    tiersCheck: { kind: "yes", label: "Inclus" },
    excel: { kind: "no", label: "Non" },
    facturxOnly: { kind: "no", label: "Non" },
    paEditors: { kind: "no", label: "Propre PA" },
    manualAudit: { kind: "no", label: "Rarement" },
  },
  {
    criterion: "Audit PDF 4 mentions 2027 (natif & scanné)",
    tiersCheck: { kind: "yes", label: "Oui" },
    excel: { kind: "no", label: "Non" },
    facturxOnly: { kind: "no", label: "XML seul" },
    paEditors: { kind: "partial", label: "Modèles internes" },
    manualAudit: { kind: "yes", label: "Oui" },
  },
  {
    criterion: "Export prêt pour votre PA (Pennylane, Tiime, Sage/Cegid)",
    tiersCheck: { kind: "yes", label: "Multi-outils" },
    excel: { kind: "no", label: "À la main" },
    facturxOnly: { kind: "no", label: "Non" },
    paEditors: { kind: "partial", label: "Leur format" },
    manualAudit: { kind: "no", label: "Rarement" },
  },
  {
    criterion: "Prix fixe, jamais facturé à la ligne",
    tiersCheck: { kind: "yes", label: "49 € / 299 € HT" },
    excel: { kind: "partial", label: "Temps passé" },
    facturxOnly: { kind: "yes", label: "Souvent gratuit" },
    paEditors: { kind: "no", label: "Abonnement" },
    manualAudit: { kind: "no", label: "Sur devis" },
  },
  {
    criterion: "Zéro verrouillage fournisseur (Hors PA)",
    tiersCheck: { kind: "yes", label: "Indépendant" },
    excel: { kind: "yes", label: "Oui" },
    facturxOnly: { kind: "yes", label: "Oui" },
    paEditors: { kind: "no", label: "Engagé PA" },
    manualAudit: { kind: "yes", label: "Oui" },
  },
  {
    criterion: "Résultat immédiat sans compte ni appel commercial",
    tiersCheck: { kind: "yes", label: "60 sec" },
    excel: { kind: "partial", label: "Heures" },
    facturxOnly: { kind: "yes", label: "Oui" },
    paEditors: { kind: "no", label: "Démo / RDV" },
    manualAudit: { kind: "no", label: "RDV 30 min" },
  },
  {
    criterion: "Gratuit jusqu'à 100 clients (TPE)",
    tiersCheck: { kind: "yes", label: "0 €" },
    excel: { kind: "yes", label: "Temps passé" },
    facturxOnly: { kind: "partial", label: "Partiel" },
    paEditors: { kind: "no", label: "Abonnement" },
    manualAudit: { kind: "no", label: "Payant" },
  },
];

function StatusCell({ cell, highlight }: { cell: MatrixCell; highlight?: boolean }) {
  return (
    <td
      className={
        highlight
          ? "whitespace-nowrap bg-blue-50/60 px-4 py-3 text-center"
          : "whitespace-nowrap px-4 py-3 text-center"
      }
    >
      <div className="inline-flex flex-col items-center gap-1">
        {cell.kind === "yes" && (
          <span
            className={
              highlight
                ? "flex h-5 w-5 items-center justify-center rounded-full bg-emerald-600 text-white"
                : "flex h-5 w-5 items-center justify-center rounded-full bg-emerald-50 text-emerald-700"
            }
          >
            <Check className="h-3.5 w-3.5" aria-hidden="true" />
          </span>
        )}
        {cell.kind === "partial" && (
          <span className="flex h-5 w-5 items-center justify-center rounded-full bg-amber-50 text-amber-700">
            <Minus className="h-3.5 w-3.5" aria-hidden="true" />
          </span>
        )}
        {cell.kind === "no" && (
          <span className="flex h-5 w-5 items-center justify-center rounded-full bg-slate-100 text-slate-400">
            <X className="h-3.5 w-3.5" aria-hidden="true" />
          </span>
        )}
        <span
          className={
            highlight
              ? "text-[11px] font-semibold text-blue-900"
              : "text-[11px] font-medium text-slate-600"
          }
        >
          {cell.label}
        </span>
      </div>
    </td>
  );
}

export function ComparisonMatrix() {
  return (
    <section
      id="comparatif"
      aria-label="Comparatif des approches"
      className="mx-auto mt-16 max-w-5xl scroll-mt-20"
    >
      <div className="mb-6 text-center">
        <p className="text-xs font-semibold uppercase tracking-wider text-blue-700">
          Approche factuelle
        </p>
        <h2 className="mt-1.5 text-2xl font-bold tracking-tight text-slate-900">
          Pourquoi TiersCheck&nbsp;?
        </h2>
        <p className="mx-auto mt-1.5 max-w-2xl text-sm text-slate-600">
          Un outil indépendant pensé pour préparer vos fichiers avant de choisir ou d&apos;utiliser
          votre Plateforme Agréée.
        </p>
      </div>

      <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-xs">
        <div className="overflow-x-auto">
          <table className="w-full min-w-[760px] border-collapse text-left text-sm">
            <thead>
              <tr className="border-b border-slate-200 bg-slate-50/80 text-xs font-semibold text-slate-600">
                <th className="sticky left-0 z-10 w-[260px] bg-slate-50 px-4 py-3.5 text-slate-900">
                  Critère
                </th>
                <th className="bg-blue-50/80 px-4 py-3.5 text-center text-blue-900">
                  TiersCheck
                </th>
                <th className="px-4 py-3.5 text-center font-medium">
                  Nettoyage manuel sur Excel
                </th>
                <th className="px-4 py-3.5 text-center font-medium">
                  Validateurs Factur-X seuls
                </th>
                <th className="px-4 py-3.5 text-center font-medium">
                  Plateformes Agréées (PA) / Éditeurs
                </th>
                <th className="px-4 py-3.5 text-center font-medium">
                  Audits manuels sur rendez-vous
                </th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {ROWS.map((row) => (
                <tr key={row.criterion} className="hover:bg-slate-50/50">
                  <td className="sticky left-0 z-10 bg-white px-4 py-3 text-xs font-semibold text-slate-800 sm:text-[13px]">
                    {row.criterion}
                  </td>
                  <StatusCell cell={row.tiersCheck} highlight />
                  <StatusCell cell={row.excel} />
                  <StatusCell cell={row.facturxOnly} />
                  <StatusCell cell={row.paEditors} />
                  <StatusCell cell={row.manualAudit} />
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div className="border-t border-slate-100 bg-slate-50/60 px-4 py-2.5 text-[11px] text-slate-500">
          Comparaison fonctionnelle indicative par catégorie de solution. Faites défiler
          horizontalement sur mobile pour afficher toutes les colonnes.
        </div>
      </div>
    </section>
  );
}
