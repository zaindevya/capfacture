import Link from "next/link";
import { ShieldCheck, Upload } from "lucide-react";

import { Button } from "@/components/ui/button";

export function SiteHeader() {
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
            <span className="text-[11px] font-medium text-slate-600">
              Pré-contrôle facturation électronique
            </span>
          </span>
        </Link>

        <nav aria-label="Navigation principale" className="flex items-center gap-3">
          <Link
            href="/connexion"
            className="text-sm font-medium text-slate-600 transition-colors hover:text-slate-900"
          >
            Espace Cabinet
          </Link>
          <Button asChild variant="outline" size="sm">
            <Link href="/">
              <Upload className="h-4 w-4" aria-hidden="true" />
              Nouvelle analyse
            </Link>
          </Button>
        </nav>
      </div>
    </header>
  );
}
