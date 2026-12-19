"use client";

import { useState } from "react";
import { Lock, Sparkles } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import {
  Dialog,
  DialogClose,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";

interface LockedBannerProps {
  remainingRows: number;
}

export function LockedBanner({ remainingRows }: LockedBannerProps) {
  const [open, setOpen] = useState(false);

  return (
    <div className="relative">
      <div
        aria-hidden="true"
        className="pointer-events-none select-none overflow-hidden rounded-xl border border-slate-200 bg-white/70 p-4 blur-[3px]"
      >
        <div className="space-y-2.5 text-xs text-slate-400">
          <div className="h-4 w-3/4 rounded bg-slate-200" />
          <div className="h-4 w-5/6 rounded bg-slate-200" />
          <div className="h-4 w-2/3 rounded bg-slate-200" />
        </div>
      </div>

      <Card className="mt-4 border-blue-200 bg-gradient-to-br from-blue-50 via-white to-slate-50 shadow-sm">
        <CardContent className="flex flex-col items-start justify-between gap-4 p-6 sm:flex-row sm:items-center">
          <div className="space-y-1.5">
            <div className="inline-flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-blue-800">
              <Lock className="h-3.5 w-3.5" aria-hidden="true" />
              {remainingRows > 0
                ? `${remainingRows.toLocaleString("fr-FR")} ligne(s) supplémentaire(s) masquée(s)`
                : "Export complet verrouillé"}
            </div>
            <h3 className="text-lg font-bold text-slate-900">
              Débloquer le fichier complet et le lot Annuaire PPF — 79 € HT (paiement unique)
            </h3>
            <p className="text-sm text-slate-600">
              Inclut l&apos;enrichissement SIRENE de toutes les lignes, l&apos;export CSV/Excel
              nettoyé et le lot ZIP conforme Chorus Pro (≤ 5 000 SIREN / ≤ 900 Ko).
            </p>
          </div>

          <Dialog open={open} onOpenChange={setOpen}>
            <DialogTrigger asChild>
              <Button variant="primary" size="lg" className="shrink-0">
                <Sparkles className="h-4 w-4" aria-hidden="true" />
                Débloquer pour 79 € HT
              </Button>
            </DialogTrigger>
            <DialogContent>
              <DialogHeader>
                <DialogTitle>Paiement Stripe disponible au lancement (juin 2027)</DialogTitle>
                <DialogDescription>
                  Vous utilisez actuellement la version R&amp;D de CapFacture. Le paiement unique
                  Stripe (79 € HT) et le déverrouillage automatique des lignes 16+ seront activés
                  lors du lancement commercial en juin 2027.
                </DialogDescription>
              </DialogHeader>
              <div className="mt-4 flex justify-end">
                <DialogClose asChild>
                  <Button variant="default">Compris</Button>
                </DialogClose>
              </div>
            </DialogContent>
          </Dialog>
        </CardContent>
      </Card>
    </div>
  );
}
