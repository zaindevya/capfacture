import type { MetadataRoute } from "next";

import { buildCanonicalUrl } from "@/lib/seo";

const PUBLIC_ROUTES: Array<{
  path: string;
  changeFrequency: MetadataRoute.Sitemap[number]["changeFrequency"];
  priority: number;
}> = [
  { path: "/", changeFrequency: "weekly", priority: 1.0 },
  { path: "/audit-facture", changeFrequency: "weekly", priority: 0.9 },
  { path: "/audit-facture/exemple", changeFrequency: "monthly", priority: 0.8 },
  { path: "/factur-x", changeFrequency: "weekly", priority: 0.9 },
  { path: "/tarifs", changeFrequency: "monthly", priority: 0.8 },
  {
    path: "/nettoyer-fichier-clients-siren",
    changeFrequency: "monthly",
    priority: 0.9,
  },
  {
    path: "/annuaire-ppf-chorus-pro",
    changeFrequency: "monthly",
    priority: 0.9,
  },
  {
    path: "/audit-mentions-obligatoires-facture-2027",
    changeFrequency: "monthly",
    priority: 0.9,
  },
  {
    path: "/validateur-factur-x-gratuit",
    changeFrequency: "monthly",
    priority: 0.9,
  },
];

export default function sitemap(): MetadataRoute.Sitemap {
  const lastModified = new Date();

  return PUBLIC_ROUTES.map((route) => ({
    url: buildCanonicalUrl(route.path),
    lastModified,
    changeFrequency: route.changeFrequency,
    priority: route.priority,
  }));
}
