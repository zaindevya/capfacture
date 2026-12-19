"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { ShieldCheck } from "lucide-react";

import { cn } from "@/lib/utils";

const NAV_ITEMS = [
  { href: "/", label: "Fichier clients", match: (p: string) => p === "/" || p.startsWith("/jobs") },
  {
    href: "/audit-facture",
    label: "Audit facture PDF",
    match: (p: string) => p.startsWith("/audit-facture"),
  },
  {
    href: "/factur-x",
    label: "Factur-X",
    match: (p: string) => p.startsWith("/factur-x"),
  },
  {
    href: "/tarifs",
    label: "Tarifs",
    match: (p: string) => p.startsWith("/tarifs"),
  },
  {
    href: "/cabinet",
    label: "Espace Cabinet",
    match: (p: string) => p.startsWith("/cabinet") || p.startsWith("/connexion"),
  },
];

export function SiteHeader() {
  const pathname = usePathname() || "/";

  return (
    <header className="border-b border-slate-200 bg-white">
      <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-4 sm:px-6">
        <Link
          href="/"
          className="flex items-center gap-2.5 rounded-lg focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-slate-900 focus-visible:ring-offset-2"
        >
          <span className="flex h-9 w-9 items-center justify-center rounded-lg bg-blue-700 text-white">
            <ShieldCheck className="h-5 w-5" aria-hidden="true" />
          </span>
          <span className="flex flex-col">
            <span className="text-base font-bold tracking-tight text-slate-900">
              CapFacture
            </span>
            <span className="hidden text-[11px] font-medium text-slate-600 sm:block">
              Pré-contrôle facturation électronique
            </span>
          </span>
        </Link>

        <nav aria-label="Navigation principale" className="flex items-center gap-1 sm:gap-2">
          {NAV_ITEMS.map((item) => {
            const active = item.match(pathname);
            return (
              <Link
                key={item.href}
                href={item.href}
                className={cn(
                  "rounded-lg px-3 py-1.5 text-sm font-medium transition-colors",
                  active
                    ? "bg-blue-50 text-blue-800"
                    : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
                )}
              >
                {item.label}
              </Link>
            );
          })}
        </nav>
      </div>
    </header>
  );
}
