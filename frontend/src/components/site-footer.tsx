import Link from "next/link";
import { Lock, Mail, Server } from "lucide-react";

import { BrandLogo } from "@/components/brand-logo";
import { SeoGuidesLinks } from "@/components/seo/SeoGuidesLinks";

export function SiteFooter() {
  return (
    <footer className="mt-auto border-t border-slate-200 bg-white">
      <div className="mx-auto max-w-6xl px-4 py-10 sm:px-6">
        <div className="grid gap-8 md:grid-cols-12">
          <div className="space-y-3 md:col-span-5">
            <Link href="/" className="inline-flex items-center gap-2.5">
              <BrandLogo size="sm" />
              <span className="text-base font-bold tracking-tight text-slate-900">
                TiersCheck
              </span>
            </Link>
            <p className="text-xs leading-relaxed text-slate-600">
              TiersCheck est une Solution Compatible de préparation pré-émission pour la réforme
              2026–2027. Ce service n&apos;est pas une Plateforme Agréée (PA) et ne transmet aucune
              facture à la DGFiP ou au PPF.
            </p>
          </div>

          <div className="space-y-2.5 md:col-span-3">
            <p className="text-xs font-semibold uppercase tracking-wider text-slate-900">
              Outils
            </p>
            <ul className="space-y-2 text-xs text-slate-600">
              <li>
                <Link href="/" className="hover:text-slate-900 hover:underline">
                  Nettoyage fichier clients
                </Link>
              </li>
              <li>
                <Link href="/audit-facture" className="hover:text-slate-900 hover:underline">
                  Audit facture PDF 2027
                </Link>
              </li>
              <li>
                <Link href="/audit-facture/exemple" className="hover:text-slate-900 hover:underline">
                  Exemple d&apos;audit PDF
                </Link>
              </li>
              <li>
                <Link href="/factur-x" className="hover:text-slate-900 hover:underline">
                  Validateur Factur-X 1.10
                </Link>
              </li>
              <li>
                <Link href="/tarifs" className="hover:text-slate-900 hover:underline">
                  Tarifs B2B
                </Link>
              </li>
              <li>
                <Link href="/cabinet" className="hover:text-slate-900 hover:underline">
                  Espace Cabinet
                </Link>
              </li>
            </ul>
          </div>

          <div className="md:col-span-12">
            <SeoGuidesLinks />
          </div>

          <div className="space-y-2.5 md:col-span-4">
            <p className="text-xs font-semibold uppercase tracking-wider text-slate-900">
              Confiance &amp; Légal
            </p>
            <ul className="space-y-2 text-xs text-slate-600">
              <li>
                <Link href="/mentions-legales" className="hover:text-slate-900 hover:underline">
                  Mentions légales
                </Link>
              </li>
              <li>
                <Link href="/confidentialite" className="hover:text-slate-900 hover:underline">
                  Confidentialité &amp; RGPD
                </Link>
              </li>
              <li>
                <Link href="/cgu-cgv" className="hover:text-slate-900 hover:underline">
                  CGU / CGV B2B
                </Link>
              </li>
              <li className="pt-1">
                <a
                  href="mailto:contact@tierscheck.fr"
                  className="inline-flex items-center gap-1.5 font-medium text-blue-700 hover:underline"
                >
                  <Mail className="h-3.5 w-3.5" aria-hidden="true" />
                  contact@tierscheck.fr
                </a>
              </li>
              <li className="flex items-center gap-1.5 text-slate-600">
                <Server className="h-3.5 w-3.5 text-emerald-700" aria-hidden="true" />
                Hébergé en France (Paris · Scaleway)
              </li>
            </ul>
          </div>
        </div>

        <div className="mt-8 flex flex-col items-center justify-between gap-3 border-t border-slate-100 pt-6 text-xs text-slate-500 sm:flex-row">
          <p>© {new Date().getFullYear()} TiersCheck · Tous droits réservés</p>
          <p className="inline-flex items-center gap-1.5 font-medium text-slate-600">
            <Lock className="h-3.5 w-3.5 text-emerald-700" aria-hidden="true" />
            Hébergement UE · Purge automatique des fichiers sous 24h
          </p>
        </div>
      </div>
    </footer>
  );
}
