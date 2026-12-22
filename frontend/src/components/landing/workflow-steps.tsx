import { CheckCircle2, FileSearch, UploadCloud } from "lucide-react";

const STEPS = [
  {
    number: "01",
    title: "Importez votre fichier",
    description:
      "Sans compte, sans e-mails ni IBAN : déposez un .csv, .xlsx ou .xls avec uniquement Raison sociale, SIREN/SIRET et TVA.",
    badge: "Sans compte · 25 Mo max",
    icon: UploadCloud,
  },
  {
    number: "02",
    title: "TiersCheck répare et vérifie",
    description:
      "Réparation automatique Excel (zéro initial, notation scientifique), interrogation INSEE/SIRENE et préparation de vos lots Annuaire PPF.",
    badge: "SIRENE · Clé Luhn · Lots PPF",
    icon: FileSearch,
  },
  {
    number: "03",
    title: "Exportez, puis purgez en 1 clic",
    description:
      "Téléchargez vos fichiers propres (CSV, Excel, lots Chorus Pro < 1 Mo), puis effacez vos données en 1 clic ou via la purge automatique 24h.",
    badge: "CSV / XLSX · Purge auto 24h",
    icon: CheckCircle2,
  },
];

export function WorkflowSteps() {
  return (
    <section
      id="etapes"
      aria-label="Parcours en 3 étapes"
      className="mx-auto mt-16 max-w-5xl scroll-mt-20"
    >
      <div className="mb-8 text-center">
        <p className="text-xs font-semibold uppercase tracking-wider text-blue-700">
          Parcours express
        </p>
        <h2 className="mt-1.5 text-2xl font-bold tracking-tight text-slate-900">
          Prêt pour votre PA en moins de 60&nbsp;secondes
        </h2>
      </div>

      <div className="relative grid grid-cols-1 gap-5 md:grid-cols-3">
        {/* Subtle horizontal connector on desktop */}
        <div
          aria-hidden="true"
          className="pointer-events-none absolute left-[16%] right-[16%] top-9 hidden h-px bg-slate-200 md:block"
        />

        {STEPS.map((step) => {
          const Icon = step.icon;
          return (
            <div
              key={step.number}
              className="relative flex flex-col justify-between rounded-2xl border border-slate-200 bg-white p-5 shadow-xs"
            >
              <div>
                <div className="flex items-center justify-between gap-2">
                  <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-blue-50 text-blue-700 ring-1 ring-blue-100">
                    <Icon className="h-5 w-5" aria-hidden="true" />
                  </div>
                  <span className="font-mono text-xs font-semibold tracking-wider text-slate-400">
                    {step.number}
                  </span>
                </div>
                <h3 className="mt-4 text-base font-semibold text-slate-900">
                  {step.title}
                </h3>
                <p className="mt-2 text-sm leading-relaxed text-slate-600">
                  {step.description}
                </p>
              </div>
              <div className="mt-4 pt-2">
                <span className="inline-block rounded-md bg-slate-100 px-2 py-0.5 font-mono text-[11px] font-medium text-slate-600">
                  {step.badge}
                </span>
              </div>
            </div>
          );
        })}
      </div>
    </section>
  );
}
