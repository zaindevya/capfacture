"use client";

import { useState } from "react";
import { Loader2, Trash2 } from "lucide-react";

import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import { ApiError, deleteJob } from "@/lib/api";

interface PurgeJobButtonProps {
  jobId: string;
  onDeleted: () => void;
}

export function PurgeJobButton({ jobId, onDeleted }: PurgeJobButtonProps) {
  const [open, setOpen] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleConfirm() {
    setError(null);
    setDeleting(true);
    try {
      await deleteJob(jobId);
      setOpen(false);
      onDeleted();
    } catch (err) {
      setError(
        err instanceof ApiError
          ? err.message
          : "Impossible de supprimer les fichiers pour le moment. Veuillez réessayer."
      );
      setDeleting(false);
    }
  }

  return (
    <Dialog
      open={open}
      onOpenChange={(nextOpen) => {
        if (!deleting) {
          setError(null);
          setOpen(nextOpen);
        }
      }}
    >
      <DialogTrigger asChild>
        <Button
          type="button"
          variant="outline"
          size="sm"
          className="border-red-200 text-red-700 hover:bg-red-50 hover:text-red-800"
        >
          <Trash2 className="h-4 w-4" aria-hidden="true" />
          Supprimer définitivement mes fichiers maintenant
        </Button>
      </DialogTrigger>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Supprimer définitivement vos fichiers ?</DialogTitle>
          <DialogDescription>
            Cette action est irréversible. Le fichier importé, les résultats d&apos;analyse et les
            rapports générés seront immédiatement effacés de nos serveurs.
          </DialogDescription>
        </DialogHeader>

        {error && <p className="text-sm font-medium text-red-700">{error}</p>}

        <div className="mt-4 flex flex-wrap justify-end gap-2">
          <Button
            type="button"
            variant="outline"
            size="sm"
            disabled={deleting}
            onClick={() => setOpen(false)}
          >
            Annuler
          </Button>
          <Button
            type="button"
            variant="destructive"
            size="sm"
            disabled={deleting}
            onClick={() => void handleConfirm()}
          >
            {deleting && <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />}
            Confirmer la suppression
          </Button>
        </div>
      </DialogContent>
    </Dialog>
  );
}
