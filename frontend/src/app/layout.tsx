import type { Metadata } from "next";
import { JetBrains_Mono, Plus_Jakarta_Sans } from "next/font/google";

import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import "./globals.css";

const plusJakartaSans = Plus_Jakarta_Sans({
  subsets: ["latin"],
  weight: ["400", "500", "600", "700", "800"],
  variable: "--font-sans",
  display: "swap",
});

const jetbrainsMono = JetBrains_Mono({
  subsets: ["latin"],
  weight: ["400", "500", "600"],
  variable: "--font-mono",
  display: "swap",
});

export const metadata: Metadata = {
  title: {
    default: "TiersCheck — Pré-contrôle facturation électronique 2027",
    template: "%s | TiersCheck — Pré-contrôle facturation électronique 2027",
  },
  description:
    "Fiabilisez vos fichiers clients (SIREN, SIRET, TVA) via la base officielle SIRENE, auditez vos modèles de factures PDF et validez vos Factur-X avant la réforme 2026–2027.",
  openGraph: {
    siteName: "TiersCheck",
    title: "TiersCheck — Pré-contrôle facturation électronique 2027",
    description:
      "Fiabilisez vos fichiers clients (SIREN, SIRET, TVA) via la base officielle SIRENE, auditez vos modèles de factures PDF et validez vos Factur-X avant la réforme 2026–2027.",
    locale: "fr_FR",
    type: "website",
  },
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html
      lang="fr"
      className={`${plusJakartaSans.variable} ${jetbrainsMono.variable}`}
    >
      <body className="flex min-h-screen flex-col bg-slate-50 text-slate-900 antialiased">
        <SiteHeader />
        <main className="flex-1">{children}</main>
        <SiteFooter />
      </body>
    </html>
  );
}
