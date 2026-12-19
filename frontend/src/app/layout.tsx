import type { Metadata } from "next";

import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import "./globals.css";

export const metadata: Metadata = {
  title: "CapFacture — Pré-contrôle fichiers clients & Annuaire PPF 2027",
  description:
    "Nettoyez vos fichiers clients (SIREN, SIRET, TVA) via la base officielle SIRENE et préparez vos lots Annuaire PPF avant le 1er septembre 2027.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="fr">
      <body className="flex min-h-screen flex-col bg-slate-50 text-slate-900">
        <SiteHeader />
        <main className="flex-1">{children}</main>
        <SiteFooter />
      </body>
    </html>
  );
}
