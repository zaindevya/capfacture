"use client";

import { useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { Building2, Menu, X } from "lucide-react";

import { BrandLogo } from "@/components/brand-logo";
import { cn } from "@/lib/utils";

const MAIN_NAV_ITEMS = [
  {
    href: "/",
    label: "Fichier clients",
    match: (p: string) => p === "/" || p.startsWith("/jobs"),
  },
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
];

export function SiteHeader() {
  const pathname = usePathname() || "/";
  const [mobileOpen, setMobileOpen] = useState(false);

  const isCabinetActive = pathname.startsWith("/cabinet") || pathname.startsWith("/connexion");

  return (
    <header className="sticky top-0 z-40 border-b border-slate-200/80 bg-white/85 backdrop-blur-md">
      <div className="mx-auto flex h-16 max-w-6xl items-center justify-between gap-4 px-4 sm:px-6">
        <Link
          href="/"
          onClick={() => setMobileOpen(false)}
          className="flex shrink-0 items-center gap-2.5 rounded-lg focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-slate-900 focus-visible:ring-offset-2"
        >
          <BrandLogo />
          <span className="flex flex-col">
            <span className="text-base font-bold tracking-tight text-slate-900">
              CapFacture
            </span>
            <span className="hidden text-[11px] font-medium text-slate-500 sm:block">
              Pré-contrôle facturation 2027
            </span>
          </span>
        </Link>

        {/* Desktop navigation */}
        <nav
          aria-label="Navigation principale"
          className="hidden items-center gap-1 md:flex"
        >
          {MAIN_NAV_ITEMS.map((item) => {
            const active = item.match(pathname);
            return (
              <Link
                key={item.href}
                href={item.href}
                className={cn(
                  "whitespace-nowrap rounded-lg px-3 py-1.5 text-sm font-medium transition-colors",
                  active
                    ? "bg-blue-50 text-blue-800"
                    : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
                )}
              >
                {item.label}
              </Link>
            );
          })}

          <Link
            href="/cabinet"
            className={cn(
              "ml-2 inline-flex items-center gap-1.5 whitespace-nowrap rounded-lg border px-3.5 py-1.5 text-sm font-semibold transition-colors",
              isCabinetActive
                ? "border-blue-300 bg-blue-50 text-blue-800"
                : "border-slate-300 bg-white text-slate-900 shadow-2xs hover:bg-slate-50"
            )}
          >
            <Building2 className="h-3.5 w-3.5 text-slate-600" aria-hidden="true" />
            Espace Cabinet
          </Link>
        </nav>

        {/* Mobile menu toggle */}
        <button
          type="button"
          className="inline-flex h-10 w-10 items-center justify-center rounded-lg border border-slate-200 bg-white text-slate-700 hover:bg-slate-50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-slate-900 md:hidden"
          aria-label={mobileOpen ? "Fermer le menu" : "Ouvrir le menu"}
          aria-expanded={mobileOpen}
          aria-controls="mobile-nav"
          onClick={() => setMobileOpen((prev) => !prev)}
        >
          {mobileOpen ? (
            <X className="h-5 w-5" aria-hidden="true" />
          ) : (
            <Menu className="h-5 w-5" aria-hidden="true" />
          )}
        </button>
      </div>

      {/* Mobile navigation drawer */}
      {mobileOpen && (
        <nav
          id="mobile-nav"
          aria-label="Navigation mobile"
          className="border-t border-slate-200 bg-white px-4 py-3 shadow-lg md:hidden"
        >
          <div className="flex flex-col space-y-1">
            {MAIN_NAV_ITEMS.map((item) => {
              const active = item.match(pathname);
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  onClick={() => setMobileOpen(false)}
                  className={cn(
                    "flex min-h-[44px] items-center rounded-lg px-3 py-2 text-sm font-medium transition-colors",
                    active
                      ? "bg-blue-50 text-blue-800"
                      : "text-slate-700 hover:bg-slate-100 hover:text-slate-900"
                  )}
                >
                  {item.label}
                </Link>
              );
            })}
            <Link
              href="/cabinet"
              onClick={() => setMobileOpen(false)}
              className={cn(
                "mt-2 flex min-h-[44px] items-center gap-2 rounded-lg border px-3 py-2 text-sm font-semibold transition-colors",
                isCabinetActive
                  ? "border-blue-300 bg-blue-50 text-blue-800"
                  : "border-slate-300 bg-white text-slate-900 hover:bg-slate-50"
              )}
            >
              <Building2 className="h-4 w-4 text-slate-600" aria-hidden="true" />
              Espace Cabinet
            </Link>
          </div>
        </nav>
      )}
    </header>
  );
}
