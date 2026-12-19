"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  AlertCircle,
  Building2,
  CheckCircle2,
  FileText,
  FolderPlus,
  ImagePlus,
  Loader2,
  LogOut,
  Upload,
} from "lucide-react";

import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import {
  ApiError,
  AuthMeResponse,
  ClientFolderItem,
  createCheckoutSession,
  createClientFolder,
  getAuthMe,
  listClientFolders,
  logoutAuth,
  uploadCsvJob,
  uploadPdfAuditJob,
  uploadWorkspaceLogo,
} from "@/lib/api";

export default function CabinetDashboardPage() {
  const router = useRouter();
  const logoInputRef = useRef<HTMLInputElement>(null);

  const [auth, setAuth] = useState<AuthMeResponse | null>(null);
  const [folders, setFolders] = useState<ClientFolderItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [companyName, setCompanyName] = useState("");
  const [siren, setSiren] = useState("");
  const [creatingFolder, setCreatingFolder] = useState(false);

  const [uploadingLogo, setUploadingLogo] = useState(false);
  const [logoMessage, setLogoMessage] = useState<string | null>(null);
  const [uploadingFolderId, setUploadingFolderId] = useState<string | null>(null);
  const [checkingOut, setCheckingOut] = useState(false);
  const [paymentSuccess] = useState(() => {
    if (typeof window === "undefined") return false;
    return new URLSearchParams(window.location.search).get("payment") === "success";
  });

  const loadCabinet = useCallback(async () => {
    try {
      const me = await getAuthMe();
      setAuth(me);
      setError(null);
      if (me.workspace.is_cabinet_active) {
        const list = await listClientFolders();
        setFolders(list);
      }
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        router.replace("/connexion");
        return;
      }
      setError(
        err instanceof ApiError
          ? err.message
          : "Impossible de joindre le serveur de votre Espace Cabinet. Vérifiez votre connexion et réessayez."
      );
    } finally {
      setLoading(false);
    }
  }, [router]);

  useEffect(() => {
    let active = true;
    getAuthMe()
      .then(async (me) => {
        if (!active) return;
        setAuth(me);
        setError(null);
        if (me.workspace.is_cabinet_active) {
          const list = await listClientFolders();
          if (active) setFolders(list);
        }
      })
      .catch((err: unknown) => {
        if (!active) return;
        if (err instanceof ApiError && err.status === 401) {
          router.replace("/connexion");
          return;
        }
        setError(
          err instanceof ApiError
            ? err.message
            : "Impossible de joindre le serveur de votre Espace Cabinet. Vérifiez votre connexion et réessayez."
        );
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [router]);

  async function handleCreateFolder(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setError(null);
    setCreatingFolder(true);
    try {
      const created = await createClientFolder(companyName, siren);
      setFolders((prev) => [created, ...prev]);
      setCompanyName("");
      setSiren("");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Erreur lors de la création du dossier.");
    } finally {
      setCreatingFolder(false);
    }
  }

  async function handleLogoChange(file: File) {
    setError(null);
    setLogoMessage(null);
    setUploadingLogo(true);
    try {
      const res = await uploadWorkspaceLogo(file);
      setLogoMessage(res.message);
      setAuth((prev) =>
        prev ? { ...prev, workspace: { ...prev.workspace, has_logo: true } } : prev
      );
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Erreur lors de l'envoi du logo.");
    } finally {
      setUploadingLogo(false);
    }
  }

  async function handleFolderCsvUpload(folderId: string, file: File) {
    setError(null);
    setUploadingFolderId(folderId);
    try {
      const { job_id } = await uploadCsvJob(file, folderId);
      router.push(`/jobs/${job_id}`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Impossible d'importer ce fichier.");
      setUploadingFolderId(null);
    }
  }

  async function handleFolderPdfUpload(folderId: string, file: File) {
    setError(null);
    setUploadingFolderId(folderId);
    try {
      const { job_id } = await uploadPdfAuditJob(file, folderId);
      router.push(`/audit-facture/${job_id}`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Impossible d'importer ce fichier PDF.");
      setUploadingFolderId(null);
    }
  }

  async function handleLogout() {
    await logoutAuth();
    router.replace("/connexion");
  }

  async function handleActivateCabinet() {
    setError(null);
    setCheckingOut(true);
    try {
      const { checkout_url } = await createCheckoutSession("CABINET_PASS");
      window.location.href = checkout_url;
    } catch (err) {
      setError(
        err instanceof ApiError
          ? err.message
          : "Impossible d'initialiser le paiement Stripe."
      );
      setCheckingOut(false);
    }
  }

  if (loading) {
    return (
      <div className="mx-auto flex max-w-5xl items-center gap-3 px-4 py-12 text-sm text-slate-700 sm:px-6">
        <Loader2 className="h-5 w-5 animate-spin text-blue-700" aria-hidden="true" />
        <span>Chargement de votre espace cabinet…</span>
      </div>
    );
  }

  if (!auth) {
    return (
      <div className="mx-auto max-w-lg px-4 py-16 sm:px-6">
        <Card>
          <CardHeader>
            <CardTitle className="text-lg">Espace Cabinet indisponible</CardTitle>
            <CardDescription>
              Nous n&apos;avons pas pu charger votre session cabinet pour le moment.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            {error && (
              <Alert variant="destructive">
                <AlertCircle className="h-4 w-4" aria-hidden="true" />
                <AlertTitle>Connexion impossible</AlertTitle>
                <AlertDescription>{error}</AlertDescription>
              </Alert>
            )}
            <div className="flex flex-wrap items-center gap-2.5">
              <Button
                type="button"
                variant="primary"
                onClick={() => {
                  setLoading(true);
                  setError(null);
                  void loadCabinet();
                }}
              >
                Réessayer
              </Button>
              <Button asChild variant="outline">
                <Link href="/connexion">Se connecter à l&apos;Espace Cabinet</Link>
              </Button>
            </div>
          </CardContent>
        </Card>
      </div>
    );
  }

  const isActive = auth.workspace.is_cabinet_active;

  return (
    <div className="mx-auto max-w-5xl space-y-6 px-4 py-8 sm:px-6">
      <div className="flex flex-wrap items-center justify-between gap-4 border-b border-slate-200 pb-5">
        <div>
          <div className="flex items-center gap-2.5">
            <h1 className="text-2xl font-bold tracking-tight text-slate-900">
              {auth.workspace.name}
            </h1>
            <Badge variant={isActive ? "success" : "default"}>
              {isActive ? "Pack Cabinet actif" : "Pack Cabinet inactif"}
            </Badge>
          </div>
          <p className="mt-1 text-sm text-slate-600">{auth.user.email}</p>
        </div>

        <Button variant="outline" size="sm" onClick={handleLogout}>
          <LogOut className="h-4 w-4" aria-hidden="true" />
          Se déconnecter
        </Button>
      </div>

      {error && (
        <Alert variant="destructive">
          <AlertCircle className="h-4 w-4" aria-hidden="true" />
          <AlertTitle>Action impossible</AlertTitle>
          <AlertDescription>{error}</AlertDescription>
        </Alert>
      )}

      {paymentSuccess && (
        <Alert className="border-emerald-200 bg-emerald-50 text-emerald-950">
          <CheckCircle2 className="h-4 w-4 text-emerald-700" aria-hidden="true" />
          <AlertTitle>Paiement confirmé !</AlertTitle>
          <AlertDescription>
            {isActive
              ? "Votre Pack Cabinet est actif jusqu'au 31/10/2027. Vous pouvez créer vos dossiers clients."
              : "Confirmation en cours de réception par Stripe. Actualisez la page dans quelques secondes si votre Pack n'apparaît pas encore actif."}
          </AlertDescription>
        </Alert>
      )}

      {!isActive ? (
        <Alert>
          <Building2 className="h-4 w-4" aria-hidden="true" />
          <AlertTitle>Aucun Pack Cabinet actif</AlertTitle>
          <AlertDescription className="space-y-3">
            <p>
              Votre compte est bien connecté, mais aucun Pack Cabinet actif n&apos;est associé à
              cet espace. Activez un Pack Cabinet (299 € HT jusqu&apos;au 31/10/2027) pour créer
              des dossiers clients isolés, personnaliser vos rapports PDF avec votre logo et
              débloquer l&apos;ensemble des traitements.
            </p>
            <div className="flex flex-wrap items-center gap-2">
              <Button
                type="button"
                variant="primary"
                size="sm"
                disabled={checkingOut}
                onClick={() => void handleActivateCabinet()}
              >
                {checkingOut && <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />}
                Activer le Pack Cabinet — 299 € HT
              </Button>
              <Button asChild variant="outline" size="sm">
                <Link href="/tarifs">Voir le détail des tarifs</Link>
              </Button>
            </div>
          </AlertDescription>
        </Alert>
      ) : (
        <div className="grid gap-6 md:grid-cols-3">
          <div className="space-y-6 md:col-span-1">
            <Card>
              <CardHeader>
                <CardTitle className="text-base">Logo du cabinet</CardTitle>
                <CardDescription>
                  PNG ou JPEG (2 Mo max) affiché sur vos futurs rapports d&apos;audit PDF.
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-3">
                <input
                  ref={logoInputRef}
                  type="file"
                  accept="image/png,image/jpeg"
                  className="sr-only"
                  onChange={(e) => {
                    const file = e.target.files?.[0];
                    if (file) void handleLogoChange(file);
                    e.target.value = "";
                  }}
                />
                <Button
                  type="button"
                  variant="outline"
                  className="w-full"
                  disabled={uploadingLogo}
                  onClick={() => logoInputRef.current?.click()}
                >
                  {uploadingLogo ? (
                    <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
                  ) : (
                    <ImagePlus className="h-4 w-4" aria-hidden="true" />
                  )}
                  {auth.workspace.has_logo ? "Remplacer le logo" : "Importer un logo"}
                </Button>
                {logoMessage && (
                  <p className="flex items-center gap-1.5 text-xs font-medium text-emerald-700">
                    <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
                    {logoMessage}
                  </p>
                )}
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle className="text-base">Nouveau dossier client</CardTitle>
                <CardDescription>
                  Isolez les analyses CSV par entreprise cliente.
                </CardDescription>
              </CardHeader>
              <CardContent>
                <form onSubmit={handleCreateFolder} className="space-y-3">
                  <div>
                    <label
                      htmlFor="company_name"
                      className="block text-xs font-medium text-slate-700"
                    >
                      Raison sociale
                    </label>
                    <input
                      id="company_name"
                      type="text"
                      required
                      value={companyName}
                      onChange={(e) => setCompanyName(e.target.value)}
                      placeholder="SARL Boulangerie Dupont"
                      className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-blue-700 focus:outline-none"
                    />
                  </div>
                  <div>
                    <label htmlFor="siren" className="block text-xs font-medium text-slate-700">
                      SIREN (optionnel)
                    </label>
                    <input
                      id="siren"
                      type="text"
                      inputMode="numeric"
                      maxLength={11}
                      value={siren}
                      onChange={(e) => setSiren(e.target.value)}
                      placeholder="732829320"
                      className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-blue-700 focus:outline-none"
                    />
                  </div>
                  <Button
                    type="submit"
                    variant="primary"
                    className="w-full"
                    disabled={creatingFolder}
                  >
                    {creatingFolder ? (
                      <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
                    ) : (
                      <FolderPlus className="h-4 w-4" aria-hidden="true" />
                    )}
                    Créer le dossier
                  </Button>
                </form>
              </CardContent>
            </Card>
          </div>

          <div className="space-y-4 md:col-span-2">
            <h2 className="text-lg font-semibold text-slate-900">
              Dossiers clients ({folders.length})
            </h2>

            {folders.length === 0 ? (
              <Card>
                <CardContent className="py-8 text-center text-sm text-slate-600">
                  Aucun dossier client pour le moment. Créez votre premier dossier à gauche pour
                  lancer un pré-contrôle dédié.
                </CardContent>
              </Card>
            ) : (
              folders.map((folder) => {
                const inputId = `folder-csv-${folder.id}`;
                const pdfInputId = `folder-pdf-${folder.id}`;
                const isUploadingThis = uploadingFolderId === folder.id;
                return (
                  <Card key={folder.id}>
                    <CardHeader className="flex flex-row items-start justify-between gap-4 space-y-0">
                      <div>
                        <CardTitle className="text-base">{folder.company_name}</CardTitle>
                        <CardDescription>
                          {folder.siren ? `SIREN ${folder.siren}` : "SIREN non renseigné"}
                        </CardDescription>
                      </div>
                      <div className="flex flex-wrap items-center gap-2">
                        <input
                          id={inputId}
                          type="file"
                          accept=".csv,.xlsx,.xls"
                          className="sr-only"
                          disabled={isUploadingThis}
                          onChange={(e) => {
                            const file = e.target.files?.[0];
                            if (file) void handleFolderCsvUpload(folder.id, file);
                            e.target.value = "";
                          }}
                        />
                        <Button asChild variant="outline" size="sm" disabled={isUploadingThis}>
                          <label htmlFor={inputId} className="cursor-pointer">
                            {isUploadingThis ? (
                              <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
                            ) : (
                              <Upload className="h-4 w-4" aria-hidden="true" />
                            )}
                            Fichier clients
                          </label>
                        </Button>

                        <input
                          id={pdfInputId}
                          type="file"
                          accept=".pdf,application/pdf"
                          className="sr-only"
                          disabled={isUploadingThis}
                          onChange={(e) => {
                            const file = e.target.files?.[0];
                            if (file) void handleFolderPdfUpload(folder.id, file);
                            e.target.value = "";
                          }}
                        />
                        <Button asChild variant="outline" size="sm" disabled={isUploadingThis}>
                          <label htmlFor={pdfInputId} className="cursor-pointer">
                            <FileText className="h-4 w-4" aria-hidden="true" />
                            Auditer une facture PDF
                          </label>
                        </Button>
                      </div>
                    </CardHeader>
                    {folder.jobs.length > 0 && (
                      <CardContent className="border-t border-slate-100 pt-3">
                        <p className="mb-2 text-xs font-medium text-slate-500">
                          Analyses récentes (conservées 24h)
                        </p>
                        <ul className="space-y-1.5 text-sm">
                          {folder.jobs.map((job) => {
                            const isPdf = job.job_type === "PDF_AUDIT";
                            const href = isPdf ? `/audit-facture/${job.id}` : `/jobs/${job.id}`;
                            const label = isPdf
                              ? `Audit PDF (${job.total_rows} page${job.total_rows > 1 ? "s" : ""})`
                              : `${job.total_rows} lignes`;
                            const statusBadge =
                              job.status === "COMPLETED"
                                ? { label: "Terminé", variant: "success" as const }
                                : job.status === "PARTIAL_FREE"
                                  ? { label: "Aperçu gratuit", variant: "info" as const }
                                  : job.status === "RUNNING"
                                    ? { label: "En cours", variant: "info" as const }
                                    : job.status === "FAILED"
                                      ? { label: "Erreur", variant: "danger" as const }
                                      : { label: "En attente", variant: "default" as const };
                            return (
                              <li key={job.id} className="flex items-center justify-between gap-2">
                                <div className="flex items-center gap-2">
                                  <Link
                                    href={href}
                                    className="font-medium text-blue-700 hover:underline"
                                  >
                                    {label}
                                  </Link>
                                  <Badge variant={statusBadge.variant}>{statusBadge.label}</Badge>
                                </div>
                                <span className="text-xs text-slate-500">
                                  {new Date(job.created_at).toLocaleTimeString("fr-FR", {
                                    hour: "2-digit",
                                    minute: "2-digit",
                                  })}
                                </span>
                              </li>
                            );
                          })}
                        </ul>
                      </CardContent>
                    )}
                  </Card>
                );
              })
            )}
          </div>
        </div>
      )}
    </div>
  );
}
