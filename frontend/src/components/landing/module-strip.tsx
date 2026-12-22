import Link from "next/link";
import {
  ArrowUpRight,
  FileCode2,
  FileSpreadsheet,
  FileText,
  Layers,
} from "lucide-react";

const MODULES = [
  {
    href: "#apercu-nettoyage",
    title: "Nettoyage Excel & SIRENE",
    subtitle: "Réparation SIRET + entreprises fermées",
    icon: FileSpreadsheet,
    isExternal: false,
  },
  {
    href: "#etapes",
    title: "Pont Annuaire PPF (Chorus Pro)",
    subtitle: "Lots .txt < 1 Mo + fusion statut PA",
    icon: Layers,
    isExternal: false,
  },
  {
    href: "/audit-facture",
    title: "Audit Facture PDF 2027",
    subtitle: "4 nouvelles mentions CGI, natif & scanné",
    icon: FileText,
    isExternal: true,
  },
  {
    href: "/factur-x",
    title: "Validateur Factur-X 1.10",
    subtitle: "Contrôle en 3 étapes traduit en français clair",
    icon: FileCode2,
    isExternal: true,
  },
];

export function ModuleStrip() {
  return (
    <nav
      aria-label="Les 4 modules de pré-contrôle TiersCheck"
      className="mx-auto mt-8 max-w-5xl"
    >
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
        {MODULES.map((mod) => {
          const Icon = mod.icon;
          const inner = (
            <>
              <div className="flex items-start justify-between gap-2">
                <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-blue-50 text-blue-700 ring-1 ring-blue-100/80 transition-colors group-hover:bg-blue-600 group-hover:text-white group-hover:ring-blue-600">
                  <Icon className="h-4 w-4" aria-hidden="true" />
                </div>
                <ArrowUpRight
                  className="h-4 w-4 shrink-0 text-slate-300 transition-colors group-hover:text-blue-600"
                  aria-hidden="true"
                />
              </div>
              <div className="mt-2.5">
                <p className="text-sm font-semibold leading-snug text-slate-900">
                  {mod.title}
                </p>
                <p className="mt-0.5 text-xs leading-relaxed text-slate-600">
                  {mod.subtitle}
                </p>
              </div>
            </>
          );

          const className =
            "group flex flex-col justify-between rounded-xl border border-slate-200/90 bg-white/95 p-3.5 text-left shadow-xs transition-all hover:border-blue-300 hover:bg-white hover:shadow-md focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-700 focus-visible:ring-offset-2";

          return mod.isExternal ? (
            <Link key={mod.title} href={mod.href} className={className}>
              {inner}
            </Link>
          ) : (
            <a key={mod.title} href={mod.href} className={className}>
              {inner}
            </a>
          );
        })}
      </div>
    </nav>
  );
}
