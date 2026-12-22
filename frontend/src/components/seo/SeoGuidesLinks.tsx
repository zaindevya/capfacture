import Link from "next/link";

export interface SeoGuideLink {
  href: string;
  label: string;
}

export const SEO_GUIDE_LINKS: SeoGuideLink[] = [
  {
    href: "/nettoyer-fichier-clients-siren",
    label: "Nettoyer un fichier clients SIREN",
  },
  {
    href: "/annuaire-ppf-chorus-pro",
    label: "Lots Annuaire PPF Chorus Pro",
  },
  {
    href: "/audit-mentions-obligatoires-facture-2027",
    label: "4 nouvelles mentions facture 2027",
  },
  {
    href: "/validateur-factur-x-gratuit",
    label: "Validateur Factur-X 1.10 gratuit",
  },
];

export function SeoGuidesLinks() {
  return (
    <div className="space-y-2.5">
      <p className="text-xs font-semibold uppercase tracking-wider text-slate-900">
        Guides 2027
      </p>
      <ul className="space-y-2 text-xs text-slate-600">
        {SEO_GUIDE_LINKS.map((link) => (
          <li key={link.href}>
            <Link href={link.href} className="hover:text-slate-900 hover:underline">
              {link.label}
            </Link>
          </li>
        ))}
      </ul>
    </div>
  );
}
