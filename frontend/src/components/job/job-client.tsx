"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { AlertCircle, ArrowLeft, CheckCircle2, Clock, Loader2 } from "lucide-react";

import { LockedBanner } from "@/components/job/locked-banner";
import { PreviewTable } from "@/components/job/preview-table";
import { PurgeJobButton } from "@/components/job/purge-job-button";
import { SummaryKpis } from "@/components/job/summary-kpis";
import { UnlockedPanel } from "@/components/job/unlocked-panel";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Progress } from "@/components/ui/progress";
import {
  ApiError,
  getJobEventsUrl,
  getJobPreview,
  type JobPreviewResponse,
  type JobProgressEvent,
} from "@/lib/api";
import { getJobStatusLabel } from "@/lib/status-labels";

interface JobClientProps {
  jobId: string;
  paymentStatus?: string;
}

export function JobClient({ jobId, paymentStatus }: JobClientProps) {
  const [preview, setPreview] = useState<JobPreviewResponse | null>(null);
  const [liveProgress, setLiveProgress] = useState<JobProgressEvent | null>(null);
  const [loading, setLoading] = useState(true);
  const [deleted, setDeleted] = useState(false);
  const [errorState, setErrorState] = useState<{ status: number; message: string } | null>(
    null
  );

  const fetchPreview = useCallback(async () => {
    try {
      const data = await getJobPreview(jobId);
      setPreview(data);
      setErrorState(null);
    } catch (err) {
      if (err instanceof ApiError) {
        setErrorState({ status: err.status, message: err.message });
      } else {
        setErrorState({
          status: 500,
          message: "Impossible de charger les résultats de cette analyse.",
        });
      }
    } finally {
      setLoading(false);
    }
  }, [jobId]);

  useEffect(() => {
    let active = true;
    getJobPreview(jobId)
      .then((data) => {
        if (!active) return;
        setPreview(data);
        setErrorState(null);
      })
      .catch((err: unknown) => {
        if (!active) return;
        if (err instanceof ApiError) {
          setErrorState({ status: err.status, message: err.message });
        } else {
          setErrorState({
            status: 500,
            message: "Impossible de charger les résultats de cette analyse.",
          });
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [jobId]);

  const currentStatus = liveProgress?.status ?? preview?.status;
  const shouldStream =
    !deleted && (currentStatus === "PENDING" || currentStatus === "RUNNING");

  useEffect(() => {
    if (paymentStatus !== "success" || !preview) return;
    if (preview.is_unlocked && preview.status !== "PARTIAL_FREE") return;

    let attempts = 0;
    const timer = window.setInterval(() => {
      attempts += 1;
      void fetchPreview();
      if (attempts >= 15) {
        window.clearInterval(timer);
      }
    }, 2000);

    return () => {
      window.clearInterval(timer);
    };
  }, [paymentStatus, preview, fetchPreview]);

  useEffect(() => {
    if (!shouldStream) return;

    const source = new EventSource(getJobEventsUrl(jobId), {
      withCredentials: true,
    });

    source.onmessage = (event) => {
      try {
        const parsed = JSON.parse(event.data) as JobProgressEvent;
        setLiveProgress(parsed);
        if (
          parsed.status === "PARTIAL_FREE" ||
          parsed.status === "COMPLETED" ||
          parsed.status === "FAILED"
        ) {
          source.close();
          void fetchPreview();
        }
      } catch {
        // Ignore malformed SSE frames
      }
    };

    source.onerror = () => {
      source.close();
    };

    return () => {
      source.close();
    };
  }, [jobId, shouldStream, fetchPreview]);

  if (deleted) {
    return (
      <div className="mx-auto max-w-xl px-4 py-16">
        <Card>
          <CardHeader>
            <div className="mb-2 flex h-11 w-11 items-center justify-center rounded-full bg-emerald-50 text-emerald-700">
              <CheckCircle2 className="h-5 w-5" aria-hidden="true" />
            </div>
            <CardTitle>Suppression effectuée</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <p className="text-sm text-slate-600">
              Vos fichiers et résultats ont été définitivement supprimés de nos serveurs.
            </p>
            <Button asChild variant="primary">
              <Link href="/">
                <ArrowLeft className="h-4 w-4" aria-hidden="true" />
                Importer un nouveau fichier
              </Link>
            </Button>
          </CardContent>
        </Card>
      </div>
    );
  }

  if (loading) {
    return (
      <div className="mx-auto flex max-w-5xl items-center justify-center px-4 py-20">
        <div className="flex items-center gap-3 text-sm font-medium text-slate-600">
          <Loader2 className="h-5 w-5 animate-spin text-blue-700" aria-hidden="true" />
          Chargement de votre analyse…
        </div>
      </div>
    );
  }

  if (errorState) {
    const isExpired = errorState.status === 410;
    return (
      <div className="mx-auto max-w-xl px-4 py-16">
        <Card>
          <CardHeader>
            <div className="mb-2 flex h-11 w-11 items-center justify-center rounded-full bg-amber-50 text-amber-800">
              {isExpired ? (
                <Clock className="h-5 w-5" aria-hidden="true" />
              ) : (
                <AlertCircle className="h-5 w-5" aria-hidden="true" />
              )}
            </div>
            <CardTitle>
              {isExpired ? "Ce fichier a expiré (purge RGPD 24h)." : "Analyse introuvable."}
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <p className="text-sm text-slate-600">
              {isExpired
                ? "Conformément à notre politique RGPD, les fichiers importés et leurs résultats sont automatiquement supprimés après 24 heures."
                : errorState.message}
            </p>
            <Button asChild variant="primary">
              <Link href="/">
                <ArrowLeft className="h-4 w-4" aria-hidden="true" />
                Importer un nouveau fichier
              </Link>
            </Button>
          </CardContent>
        </Card>
      </div>
    );
  }

  if (!preview) return null;

  const progressPct =
    liveProgress?.progress ??
    (preview.total_rows > 0
      ? Math.round((preview.processed_rows / preview.total_rows) * 100)
      : 0);
  const processedRows = liveProgress?.processed_rows ?? preview.processed_rows;
  const totalRows = liveProgress?.total_rows ?? preview.total_rows;
  const etaSeconds = liveProgress?.eta_seconds ?? null;
  const remainingRows = Math.max(0, preview.total_rows - preview.rows.length);

  return (
    <div className="mx-auto max-w-6xl space-y-6 px-4 py-8 sm:px-6">
      <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">
            Résultats du pré-contrôle clients
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            {getJobStatusLabel(currentStatus ?? preview.status, preview.total_rows)}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <PurgeJobButton jobId={jobId} onDeleted={() => setDeleted(true)} />
          <Button asChild variant="outline" size="sm">
            <Link href="/">
              <ArrowLeft className="h-4 w-4" aria-hidden="true" />
              Analyser un autre fichier
            </Link>
          </Button>
        </div>
      </div>

      {paymentStatus === "success" && (
        <Alert className="border-emerald-200 bg-emerald-50 text-emerald-950">
          <CheckCircle2 className="h-4 w-4 text-emerald-700" aria-hidden="true" />
          <AlertTitle>Paiement confirmé !</AlertTitle>
          <AlertDescription>
            {preview.is_unlocked
              ? "Votre fichier est débloqué. L'enrichissement SIRENE des lignes restantes et les exports complets sont disponibles."
              : "Confirmation en cours de réception… L'enrichissement SIRENE des lignes 101+ va démarrer automatiquement."}
          </AlertDescription>
        </Alert>
      )}

      {shouldStream && (
        <Card aria-live="polite">
          <CardHeader className="pb-3">
            <div className="flex items-center justify-between text-sm">
              <span className="font-semibold text-slate-900">
                Enrichissement SIRENE en cours…
              </span>
              <span className="font-mono text-xs text-slate-600">
                {processedRows.toLocaleString("fr-FR")} / {totalRows.toLocaleString("fr-FR")}{" "}
                lignes ({progressPct}%)
              </span>
            </div>
          </CardHeader>
          <CardContent className="space-y-2">
            <Progress value={progressPct} aria-label="Progression du traitement" />
            {etaSeconds !== null && etaSeconds > 0 && (
              <p className="text-xs text-slate-600">
                Temps restant estimé : environ {etaSeconds} s
              </p>
            )}
          </CardContent>
        </Card>
      )}

      {currentStatus === "FAILED" && (
        <Alert variant="destructive">
          <AlertCircle className="h-4 w-4" aria-hidden="true" />
          <AlertTitle>Erreur de traitement</AlertTitle>
          <AlertDescription>
            Une erreur est survenue pendant l&apos;enrichissement SIRENE. Vous pouvez relancer
            l&apos;importation depuis l&apos;accueil.
          </AlertDescription>
        </Alert>
      )}

      <SummaryKpis stats={preview.summary_stats} />

      <PreviewTable
        rows={preview.rows}
        totalRows={preview.total_rows}
        isUnlocked={preview.is_unlocked}
      />

      {preview.is_unlocked ? (
        <UnlockedPanel jobId={jobId} onAnnuaireImported={fetchPreview} />
      ) : (
        <LockedBanner jobId={jobId} remainingRows={remainingRows} />
      )}
    </div>
  );
}
