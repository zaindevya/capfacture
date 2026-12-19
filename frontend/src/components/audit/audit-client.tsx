"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import {
  AlertCircle,
  ArrowLeft,
  Clock,
  Download,
  Loader2,
  Lock,
} from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Progress } from "@/components/ui/progress";
import {
  ApiError,
  type AuditRuleResult,
  type AuditRuleStatus,
  downloadPdfAuditReport,
  getJobEventsUrl,
  getPdfAudit,
  type JobProgressEvent,
  type PdfAuditResponse,
} from "@/lib/api";

interface AuditClientProps {
  jobId: string;
}

function StatusBadge({ status }: { status: AuditRuleStatus }) {
  if (status === "GREEN") {
    return <Badge variant="success">Conforme</Badge>;
  }
  if (status === "AMBER") {
    return <Badge variant="warning">À vérifier</Badge>;
  }
  return <Badge variant="danger">Non conforme</Badge>;
}

function RuleSection({
  title,
  subtitle,
  rules,
}: {
  title: string;
  subtitle: string;
  rules: AuditRuleResult[];
}) {
  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-lg">{title}</CardTitle>
        <CardDescription>{subtitle}</CardDescription>
      </CardHeader>
      <CardContent className="divide-y divide-slate-100 p-0">
        {rules.map((rule) => (
          <div key={rule.rule_id} className="space-y-1.5 px-6 py-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <p className="text-sm font-semibold text-slate-900">{rule.label_fr}</p>
                <p className="text-xs text-slate-500">{rule.legal_basis}</p>
              </div>
              <StatusBadge status={rule.status} />
            </div>
            <p className="text-sm text-slate-700">{rule.explanation_fr}</p>
            {rule.recommendation_fr && rule.status !== "GREEN" && (
              <p className="text-xs font-medium text-slate-600">
                Recommandation : {rule.recommendation_fr}
              </p>
            )}
          </div>
        ))}
      </CardContent>
    </Card>
  );
}

export function AuditClient({ jobId }: AuditClientProps) {
  const [audit, setAudit] = useState<PdfAuditResponse | null>(null);
  const [liveProgress, setLiveProgress] = useState<JobProgressEvent | null>(null);
  const [loading, setLoading] = useState(true);
  const [downloading, setDownloading] = useState(false);
  const [downloadError, setDownloadError] = useState<string | null>(null);
  const [errorState, setErrorState] = useState<{ status: number; message: string } | null>(
    null
  );

  const fetchAudit = useCallback(async () => {
    try {
      const data = await getPdfAudit(jobId);
      setAudit(data);
      setErrorState(null);
    } catch (err) {
      if (err instanceof ApiError) {
        setErrorState({ status: err.status, message: err.message });
      } else {
        setErrorState({
          status: 500,
          message: "Impossible de charger les résultats de cet audit.",
        });
      }
    } finally {
      setLoading(false);
    }
  }, [jobId]);

  useEffect(() => {
    let active = true;
    getPdfAudit(jobId)
      .then((data) => {
        if (!active) return;
        setAudit(data);
        setErrorState(null);
      })
      .catch((err: unknown) => {
        if (!active) return;
        if (err instanceof ApiError) {
          setErrorState({ status: err.status, message: err.message });
        } else {
          setErrorState({
            status: 500,
            message: "Impossible de charger les résultats de cet audit.",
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

  const currentStatus = liveProgress?.status ?? audit?.status;
  const shouldStream = currentStatus === "PENDING" || currentStatus === "RUNNING";

  useEffect(() => {
    if (!shouldStream) return;

    const source = new EventSource(getJobEventsUrl(jobId), {
      withCredentials: true,
    });

    source.onmessage = (event) => {
      try {
        const parsed = JSON.parse(event.data) as JobProgressEvent;
        setLiveProgress(parsed);
        if (parsed.status === "COMPLETED" || parsed.status === "FAILED") {
          source.close();
          void fetchAudit();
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
  }, [jobId, shouldStream, fetchAudit]);

  async function handleDownloadReport() {
    setDownloadError(null);
    setDownloading(true);
    try {
      await downloadPdfAuditReport(jobId);
    } catch (err) {
      setDownloadError(
        err instanceof ApiError ? err.message : "Impossible de télécharger le rapport PDF."
      );
    } finally {
      setDownloading(false);
    }
  }

  if (loading) {
    return (
      <div className="mx-auto flex max-w-5xl items-center justify-center px-4 py-20">
        <div className="flex items-center gap-3 text-sm font-medium text-slate-600">
          <Loader2 className="h-5 w-5 animate-spin text-blue-700" aria-hidden="true" />
          Chargement de votre audit PDF…
        </div>
      </div>
    );
  }

  if (errorState) {
    const isExpired = errorState.status === 410;
    const isLimit = errorState.status === 402;
    return (
      <div className="mx-auto max-w-xl px-4 py-16">
        <Card>
          <CardHeader>
            <div className="mb-2 flex h-11 w-11 items-center justify-center rounded-full bg-amber-50 text-amber-800">
              {isExpired ? (
                <Clock className="h-5 w-5" aria-hidden="true" />
              ) : isLimit ? (
                <Lock className="h-5 w-5" aria-hidden="true" />
              ) : (
                <AlertCircle className="h-5 w-5" aria-hidden="true" />
              )}
            </div>
            <CardTitle>
              {isExpired
                ? "Ce fichier a expiré (purge RGPD 24h)."
                : isLimit
                  ? "Audit gratuit déjà utilisé"
                  : "Audit introuvable."}
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <p className="text-sm text-slate-600">
              {isExpired
                ? "Conformément à notre politique RGPD, les factures importées et leurs rapports sont automatiquement supprimés après 24 heures."
                : errorState.message}
            </p>
            <div className="flex flex-wrap gap-2">
              <Button asChild variant="outline">
                <Link href="/audit-facture">
                  <ArrowLeft className="h-4 w-4" aria-hidden="true" />
                  Nouvel audit PDF
                </Link>
              </Button>
              {isLimit && (
                <Button asChild variant="primary">
                  <Link href="/connexion">Espace Cabinet</Link>
                </Button>
              )}
            </div>
          </CardContent>
        </Card>
      </div>
    );
  }

  if (!audit) return null;

  if (currentStatus === "PENDING" || currentStatus === "RUNNING") {
    const progressPct = liveProgress?.progress ?? audit.progress_pct ?? 10;
    return (
      <div className="mx-auto max-w-2xl px-4 py-16">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2.5">
              <Loader2 className="h-5 w-5 animate-spin text-blue-700" aria-hidden="true" />
              Audit de conformité en cours…
            </CardTitle>
            <CardDescription>
              Extraction des mentions et vérification des règles CGI 2027.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            <Progress value={progressPct} />
            <p className="text-xs text-slate-500">Progression : {progressPct} %</p>
          </CardContent>
        </Card>
      </div>
    );
  }

  if (currentStatus === "FAILED") {
    return (
      <div className="mx-auto max-w-xl px-4 py-16">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-red-800">
              <AlertCircle className="h-5 w-5" aria-hidden="true" />
              L&apos;audit n&apos;a pas pu aboutir
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <p className="text-sm text-slate-600">
              Une erreur technique est survenue lors de l&apos;analyse de ce document PDF.
            </p>
            <Button asChild variant="outline">
              <Link href="/audit-facture">
                <ArrowLeft className="h-4 w-4" aria-hidden="true" />
                Importer une autre facture
              </Link>
            </Button>
          </CardContent>
        </Card>
      </div>
    );
  }

  const evaluation = audit.rule_results;
  const rules2027 = evaluation?.rules.filter((r) => r.category === "MENTIONS_2027") ?? [];
  const rulesB2B = evaluation?.rules.filter((r) => r.category === "MENTIONS_B2B") ?? [];
  const score = evaluation?.overall_score ?? audit.overall_score ?? 0;

  return (
    <div className="mx-auto max-w-5xl space-y-6 px-4 py-8 sm:px-6">
      <div className="flex flex-wrap items-center justify-between gap-4 border-b border-slate-200 pb-5">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">
            Résultat de l&apos;audit de conformité
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            Référence : {audit.job_id.slice(0, 8)} · Purge automatique sous 24h
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <Button asChild variant="outline" size="sm">
            <Link href="/audit-facture">Nouvel audit</Link>
          </Button>
          {audit.report_ready && (
            <Button
              type="button"
              variant="primary"
              size="sm"
              disabled={downloading}
              onClick={handleDownloadReport}
            >
              {downloading ? (
                <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
              ) : (
                <Download className="h-4 w-4" aria-hidden="true" />
              )}
              Télécharger le rapport PDF
            </Button>
          )}
        </div>
      </div>

      {downloadError && (
        <p className="text-sm font-medium text-red-700">{downloadError}</p>
      )}

      {evaluation && (
        <div className="grid gap-4 sm:grid-cols-4">
          <Card>
            <CardContent className="pt-6">
              <p className="text-xs font-medium uppercase tracking-wide text-slate-500">
                Indice de préparation
              </p>
              <p className="mt-1 text-3xl font-bold text-blue-800">{score}/100</p>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="pt-6">
              <p className="text-xs font-medium uppercase tracking-wide text-slate-500">
                Conformes
              </p>
              <p className="mt-1 text-3xl font-bold text-emerald-700">
                {evaluation.green_count}
              </p>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="pt-6">
              <p className="text-xs font-medium uppercase tracking-wide text-slate-500">
                À vérifier
              </p>
              <p className="mt-1 text-3xl font-bold text-amber-700">
                {evaluation.amber_count}
              </p>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="pt-6">
              <p className="text-xs font-medium uppercase tracking-wide text-slate-500">
                Non conformes
              </p>
              <p className="mt-1 text-3xl font-bold text-red-700">
                {evaluation.red_count}
              </p>
            </CardContent>
          </Card>
        </div>
      )}

      <RuleSection
        title="4 nouvelles mentions — réforme 2027"
        subtitle="Mentions obligatoires issues de l'article 242 nonies A du CGI et du décret 2022-1299."
        rules={rules2027}
      />

      <RuleSection
        title="Mentions B2B obligatoires"
        subtitle="Mentions usuelles du Code de commerce (Art. L441-9) et du CGI."
        rules={rulesB2B}
      />
    </div>
  );
}
