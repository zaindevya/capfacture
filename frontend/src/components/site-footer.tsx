import Link from "next/link";

export function SiteFooter() {
  return (
    <footer className="mt-auto border-t border-slate-200 bg-white py-6">
      <div className="mx-auto max-w-6xl space-y-3 px-4 sm:px-6">
        <p className="text-center text-xs leading-relaxed text-slate-600">
          CapFacture est une Solution Compatible de préparation pré-émission. Ce service n&apos;est
          pas une Plateforme Agréée (PA) et ne transmet aucune facture à la DGFiP ou au PPF. Purge
          automatique des fichiers sous 24h.
        </p>
        <nav
          aria-label="Liens légaux et tarifs"
          className="flex flex-wrap items-center justify-center gap-x-5 gap-y-2 text-xs text-slate-600"
        >
          <Link href="/tarifs" className="hover:text-slate-900 hover:underline">
            Tarifs
          </Link>
          <Link href="/mentions-legales" className="hover:text-slate-900 hover:underline">
            Mentions légales
          </Link>
          <Link href="/confidentialite" className="hover:text-slate-900 hover:underline">
            Confidentialité &amp; RGPD
          </Link>
          <Link href="/cgu-cgv" className="hover:text-slate-900 hover:underline">
            CGU / CGV
          </Link>
        </nav>
      </div>
    </footer>
  );
}
