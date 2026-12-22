export type JobStatus =
  | "PENDING"
  | "RUNNING"
  | "PARTIAL_FREE"
  | "COMPLETED"
  | "FAILED";

export type CleanRowStatus =
  | "PENDING_DINUM"
  | "VALID"
  | "FUZZY_MATCH"
  | "CLOSED_ENTITY"
  | "[NON-DIFFUSIBLE]"
  | "NOT_FOUND_OR_NON_DIFFUSIBLE"
  | "APPROXIMATE_SIRET"
  | "INVALID_SIREN"
  | "INVALID_SIRET"
  | "MISSING_SIREN"
  | "UNRESOLVED"
  | "DINUM_UNAVAILABLE"
  | "SIREN_SIRET_MISMATCH"
  | "AMBIGUOUS_MATCH"
  | "ESTABLISHMENT_CLOSED"
  | "ESTABLISHMENT_NOT_FOUND";

export interface JobProgressEvent {
  progress: number;
  processed_rows: number;
  total_rows: number;
  status: JobStatus;
  eta_seconds: number | null;
}

export interface SummaryStats {
  total_rows: number;
  valid_local_siren: number;
  invalid_siren: number;
  approximate_siret: number;
  missing_siren: number;
  duplicate_siren: number;
  tva_computed: number;
  invalid_tva: number;
  dinum_enriched: number;
  valid_active: number;
  fuzzy_matched: number;
  closed_entities: number;
  non_diffusible: number;
  not_found_or_non_diffusible: number;
  unresolved: number;
  dinum_unavailable: number;
  siren_siret_mismatch?: number;
  ambiguous_match?: number;
  establishment_closed?: number;
  establishment_not_found?: number;
}

export interface EnrichedRowData {
  siren: string | null;
  siret: string | null;
  tva_intra: string | null;
  tva_valid: boolean | null;
  tva_computed: boolean | null;
  tva_source?: "USER" | "CALCULATED" | null;
  tva_status?: "USER_VALID" | "CALCULATED_THEORETICAL" | "INVALID" | "SIREN_MISMATCH" | null;
  flags: string[];
  route_to_fuzzy: boolean;
  surviving_prefix: string | null;
  raw_name: string | null;
  raw_address: string | null;
  raw_code_postal: string | null;
  raison_sociale: string | null;
  adresse: string | null;
  dinum_enriched: boolean;
  confidence_score: number | null;
  pa_status: string | null;
  pa_routing_id: string | null;
}

export interface CleanRowItem {
  row_index: number;
  matched_siren: string | null;
  status: CleanRowStatus | string;
  raw_data: Record<string, unknown>;
  enriched_data: EnrichedRowData | null;
}

export interface JobPreviewResponse {
  job_id: string;
  status: JobStatus;
  total: number;
  total_rows: number;
  processed_rows: number;
  is_unlocked: boolean;
  summary_stats: SummaryStats;
  rows: CleanRowItem[];
}

export interface AnnuaireImportResponse {
  matched: number;
  unmatched: number;
  total: number;
}

export class ApiError extends Error {
  status: number;

  constructor(status: number, message: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

export function getApiBaseUrl(): string {
  return process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
}

async function parseErrorDetail(res: Response, fallback: string): Promise<string> {
  try {
    const data = (await res.json()) as { detail?: unknown };
    if (typeof data.detail === "string" && data.detail.trim()) {
      return data.detail;
    }
  } catch {
    // Ignore non-JSON error bodies
  }
  if (res.status === 410) {
    return "Ce fichier a expiré (purge RGPD 24h).";
  }
  if (res.status === 404) {
    return "Analyse introuvable.";
  }
  return fallback;
}

export async function uploadCsvJob(
  file: File,
  clientFolderId?: string
): Promise<{ job_id: string }> {
  const formData = new FormData();
  formData.append("file", file);
  if (clientFolderId) {
    formData.append("client_folder_id", clientFolderId);
  }

  const res = await fetch(`${getApiBaseUrl()}/api/v1/jobs/csv`, {
    method: "POST",
    body: formData,
    credentials: "include",
  });

  if (!res.ok) {
    const msg = await parseErrorDetail(
      res,
      "Impossible d'importer ce fichier. Vérifiez le format (.csv, .xlsx, .xls) et la taille (25 Mo max)."
    );
    throw new ApiError(res.status, msg);
  }

  return (await res.json()) as { job_id: string };
}

export function getJobEventsUrl(jobId: string): string {
  return `${getApiBaseUrl()}/api/v1/jobs/${jobId}/events`;
}

export async function getJobPreview(jobId: string): Promise<JobPreviewResponse> {
  const res = await fetch(`${getApiBaseUrl()}/api/v1/jobs/${jobId}/preview`, {
    method: "GET",
    credentials: "include",
    cache: "no-store",
  });

  if (!res.ok) {
    const msg = await parseErrorDetail(
      res,
      "Impossible de charger les résultats de l'analyse."
    );
    throw new ApiError(res.status, msg);
  }

  return (await res.json()) as JobPreviewResponse;
}

function extractFilenameFromHeader(header: string | null, fallback: string): string {
  if (!header) return fallback;
  const match = header.match(/filename="?([^"]+)"?/i);
  return match?.[1] || fallback;
}

export async function deleteJob(jobId: string): Promise<{ deleted: boolean }> {
  const res = await fetch(`${getApiBaseUrl()}/api/v1/jobs/${jobId}`, {
    method: "DELETE",
    credentials: "include",
  });

  if (!res.ok) {
    const msg = await parseErrorDetail(
      res,
      "Impossible de supprimer les fichiers pour le moment. Veuillez réessayer."
    );
    throw new ApiError(res.status, msg);
  }

  return (await res.json()) as { deleted: boolean };
}

export type ExportPreset = "standard" | "pennylane" | "tiime" | "sage_cegid";

export async function downloadJobExport(
  jobId: string,
  format: "csv" | "xlsx" | "annuaire_txt",
  preset: ExportPreset = "standard"
): Promise<{ includedSirens?: number; excludedRows?: number }> {
  const presetQuery = preset === "standard" ? "" : `&preset=${preset}`;
  const res = await fetch(
    `${getApiBaseUrl()}/api/v1/jobs/${jobId}/export?format=${format}${presetQuery}`,
    {
      method: "GET",
      credentials: "include",
    }
  );

  if (!res.ok) {
    const msg = await parseErrorDetail(
      res,
      "Impossible de télécharger l'export demandé."
    );
    throw new ApiError(res.status, msg);
  }

  const includedHeader = res.headers.get("X-Annuaire-Included-Sirens");
  const excludedHeader = res.headers.get("X-Annuaire-Excluded-Rows");
  const includedSirens = includedHeader !== null ? Number(includedHeader) : undefined;
  const excludedRows = excludedHeader !== null ? Number(excludedHeader) : undefined;

  const blob = await res.blob();
  const fallbackExt = format === "annuaire_txt" ? "zip" : format;
  const filename = extractFilenameFromHeader(
    res.headers.get("Content-Disposition"),
    `tierscheck_${jobId}.${fallbackExt}`
  );

  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);

  return {
    includedSirens: Number.isFinite(includedSirens) ? includedSirens : undefined,
    excludedRows: Number.isFinite(excludedRows) ? excludedRows : undefined,
  };
}

export async function importAnnuaireResults(
  jobId: string,
  file: File
): Promise<AnnuaireImportResponse> {
  const formData = new FormData();
  formData.append("file", file);

  const res = await fetch(`${getApiBaseUrl()}/api/v1/jobs/${jobId}/annuaire-import`, {
    method: "POST",
    body: formData,
    credentials: "include",
  });

  if (!res.ok) {
    const msg = await parseErrorDetail(
      res,
      "Impossible d'importer le fichier de résultats Chorus Pro."
    );
    throw new ApiError(res.status, msg);
  }

  return (await res.json()) as AnnuaireImportResponse;
}

export interface AuthMeResponse {
  user: {
    id: string;
    email: string;
  };
  workspace: {
    id: string;
    name: string;
    pass_tier: string;
    expires_at: string | null;
    is_pme_active: boolean;
    is_cabinet_active: boolean;
    has_paid_pass: boolean;
    pdf_audits_used: number;
    pdf_audits_limit: number | null;
    has_logo: boolean;
  };
}

export interface FolderJobSummary {
  id: string;
  job_type?: "CSV_CLEAN" | "PDF_AUDIT" | "FACTURX_GEN" | "FACTURX_VAL";
  status: JobStatus;
  total_rows: number;
  created_at: string;
}

export interface ClientFolderItem {
  id: string;
  company_name: string;
  siren: string | null;
  created_at: string;
  jobs: FolderJobSummary[];
}

export async function requestMagicLink(email: string): Promise<{ message: string }> {
  const res = await fetch(`${getApiBaseUrl()}/api/v1/auth/magic-link`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email }),
    credentials: "include",
  });
  if (!res.ok) {
    const msg = await parseErrorDetail(
      res,
      "Impossible d'envoyer le lien de connexion. Vérifiez votre adresse e-mail."
    );
    throw new ApiError(res.status, msg);
  }
  return (await res.json()) as { message: string };
}

export async function verifyMagicLink(token: string): Promise<AuthMeResponse> {
  const res = await fetch(`${getApiBaseUrl()}/api/v1/auth/verify`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ token }),
    credentials: "include",
  });
  if (!res.ok) {
    const msg = await parseErrorDetail(
      res,
      "Ce lien de connexion est invalide ou a expiré."
    );
    throw new ApiError(res.status, msg);
  }
  return (await res.json()) as AuthMeResponse;
}

export async function getAuthMe(): Promise<AuthMeResponse> {
  const res = await fetch(`${getApiBaseUrl()}/api/v1/auth/me`, {
    method: "GET",
    credentials: "include",
    cache: "no-store",
  });
  if (!res.ok) {
    const msg = await parseErrorDetail(res, "Session non authentifiée.");
    throw new ApiError(res.status, msg);
  }
  return (await res.json()) as AuthMeResponse;
}

export async function logoutAuth(): Promise<void> {
  await fetch(`${getApiBaseUrl()}/api/v1/auth/logout`, {
    method: "POST",
    credentials: "include",
  });
}

export async function listClientFolders(): Promise<ClientFolderItem[]> {
  const res = await fetch(`${getApiBaseUrl()}/api/v1/folders`, {
    method: "GET",
    credentials: "include",
    cache: "no-store",
  });
  if (!res.ok) {
    const msg = await parseErrorDetail(
      res,
      "Impossible de charger les dossiers clients."
    );
    throw new ApiError(res.status, msg);
  }
  const data = (await res.json()) as { folders: ClientFolderItem[] };
  return data.folders;
}

export async function createClientFolder(
  companyName: string,
  siren?: string
): Promise<ClientFolderItem> {
  const res = await fetch(`${getApiBaseUrl()}/api/v1/folders`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      company_name: companyName,
      siren: siren?.trim() ? siren.trim() : null,
    }),
    credentials: "include",
  });
  if (!res.ok) {
    const msg = await parseErrorDetail(
      res,
      "Impossible de créer le dossier client."
    );
    throw new ApiError(res.status, msg);
  }
  return (await res.json()) as ClientFolderItem;
}

export async function uploadWorkspaceLogo(
  file: File
): Promise<{ has_logo: boolean; message: string }> {
  const formData = new FormData();
  formData.append("file", file);

  const res = await fetch(`${getApiBaseUrl()}/api/v1/workspace/branding`, {
    method: "POST",
    body: formData,
    credentials: "include",
  });
  if (!res.ok) {
    const msg = await parseErrorDetail(
      res,
      "Impossible d'enregistrer le logo du cabinet (PNG ou JPEG, 2 Mo max)."
    );
    throw new ApiError(res.status, msg);
  }
  return (await res.json()) as { has_logo: boolean; message: string };
}

export type AuditRuleStatus = "GREEN" | "AMBER" | "RED";
export type AuditRuleCategory = "MENTIONS_2027" | "MENTIONS_B2B";

export interface AuditRuleResult {
  rule_id: string;
  category: AuditRuleCategory;
  label_fr: string;
  legal_basis: string;
  status: AuditRuleStatus;
  explanation_fr: string;
  recommendation_fr: string;
}

export interface AuditRuleEvaluation {
  overall_score: number;
  green_count: number;
  amber_count: number;
  red_count: number;
  rules: AuditRuleResult[];
}

export interface PdfAuditResponse {
  job_id: string;
  client_folder_id: string | null;
  status: JobStatus;
  progress_pct: number;
  overall_score: number | null;
  summary_stats: {
    page_count?: number;
    overall_score?: number;
    green_count?: number;
    amber_count?: number;
    red_count?: number;
  };
  extracted_json: Record<string, unknown> | null;
  rule_results: AuditRuleEvaluation | null;
  report_ready: boolean;
}

export async function uploadPdfAuditJob(
  file: File,
  clientFolderId?: string
): Promise<{ job_id: string }> {
  const formData = new FormData();
  formData.append("file", file);
  if (clientFolderId) {
    formData.append("client_folder_id", clientFolderId);
  }

  const res = await fetch(`${getApiBaseUrl()}/api/v1/jobs/pdf-audit`, {
    method: "POST",
    body: formData,
    credentials: "include",
  });

  if (!res.ok) {
    const msg = await parseErrorDetail(
      res,
      "Impossible d'importer ce PDF. Vérifiez le format (.pdf), la taille (10 Mo max) et le nombre de pages (20 max)."
    );
    throw new ApiError(res.status, msg);
  }

  return (await res.json()) as { job_id: string };
}

export async function getPdfAudit(jobId: string): Promise<PdfAuditResponse> {
  const res = await fetch(`${getApiBaseUrl()}/api/v1/jobs/${jobId}/audit`, {
    method: "GET",
    credentials: "include",
    cache: "no-store",
  });

  if (!res.ok) {
    const msg = await parseErrorDetail(
      res,
      "Impossible de charger les résultats de cet audit PDF."
    );
    throw new ApiError(res.status, msg);
  }

  return (await res.json()) as PdfAuditResponse;
}

export async function downloadPdfAuditReport(jobId: string): Promise<void> {
  const res = await fetch(`${getApiBaseUrl()}/api/v1/jobs/${jobId}/audit/report`, {
    method: "GET",
    credentials: "include",
  });

  if (!res.ok) {
    const msg = await parseErrorDetail(
      res,
      "Impossible de télécharger le rapport PDF."
    );
    throw new ApiError(res.status, msg);
  }

  const blob = await res.blob();
  const filename = extractFilenameFromHeader(
    res.headers.get("Content-Disposition"),
    `audit-facture-${jobId.slice(0, 8)}.pdf`
  );

  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
}

export type FacturXStageStatus = "PASSED" | "FAILED" | "SKIPPED";

export interface FacturXStageResult {
  status: FacturXStageStatus;
  label_fr: string;
  detail_fr: string;
}

export interface FacturXValidationIssue {
  rule_id: string;
  stage: "container" | "xsd" | "schematron";
  severity: "ERROR" | "WARNING";
  message_fr: string;
  remediation_fr: string;
}

export interface FacturXValidationResponse {
  valid: boolean;
  profile_detected: string | null;
  stages: {
    container: FacturXStageResult;
    xsd: FacturXStageResult;
    schematron: FacturXStageResult;
  };
  errors: FacturXValidationIssue[];
  warnings: FacturXValidationIssue[];
}

export interface FacturXPostalAddress {
  line1: string;
  postal_code: string;
  city: string;
  country_code: string;
}

export interface FacturXLineItem {
  description: string;
  quantity: number;
  unit_code: "C62" | "HUR" | "DAY";
  unit_price_ht: number;
  vat_rate: 0 | 5.5 | 10 | 20;
}

export interface FacturXInvoiceRequest {
  invoice_number: string;
  issue_date: string;
  due_date: string;
  currency: "EUR";
  operation_nature: "livraison_biens" | "prestation_services" | "operations_mixtes";
  tva_sur_debits: boolean;
  payment_terms: string;
  late_penalty_mention: string;
  recovery_40_eur_mention: string;
  seller: {
    name: string;
    siren: string;
    siret?: string | null;
    tva_intra?: string | null;
    address: FacturXPostalAddress;
  };
  buyer: {
    name: string;
    siren: string;
    billing_address: FacturXPostalAddress;
    delivery_address?: FacturXPostalAddress | null;
  };
  lines: FacturXLineItem[];
}

export async function validateFacturXFile(
  file: File
): Promise<FacturXValidationResponse> {
  const formData = new FormData();
  formData.append("file", file);

  const res = await fetch(`${getApiBaseUrl()}/api/v1/facturx/validate`, {
    method: "POST",
    body: formData,
    credentials: "include",
  });

  if (!res.ok) {
    const msg = await parseErrorDetail(
      res,
      "Impossible de valider ce fichier. Vérifiez le format (.pdf ou .xml) et la taille (10 Mo max)."
    );
    throw new ApiError(res.status, msg);
  }

  return (await res.json()) as FacturXValidationResponse;
}

export async function generateFacturXSpecimen(
  payload: FacturXInvoiceRequest
): Promise<{ blob: Blob; filename: string }> {
  const res = await fetch(`${getApiBaseUrl()}/api/v1/facturx/generate`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
    credentials: "include",
  });

  if (!res.ok) {
    const msg = await parseErrorDetail(
      res,
      "Impossible de générer le spécimen Factur-X. Vérifiez les champs saisis."
    );
    throw new ApiError(res.status, msg);
  }

  const blob = await res.blob();
  const filename = extractFilenameFromHeader(
    res.headers.get("Content-Disposition"),
    `facturx-specimen-${payload.invoice_number || "modele"}.pdf`
  );
  return { blob, filename };
}

export type BillingPlan = "PME_PASS" | "CABINET_PASS";

export async function createCheckoutSession(
  plan: BillingPlan,
  jobId?: string
): Promise<{ checkout_url: string }> {
  const res = await fetch(`${getApiBaseUrl()}/api/v1/billing/checkout`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ plan, job_id: jobId ?? null }),
    credentials: "include",
  });

  if (!res.ok) {
    const msg = await parseErrorDetail(
      res,
      "Impossible d'initialiser le paiement en ligne Stripe."
    );
    throw new ApiError(res.status, msg);
  }

  return (await res.json()) as { checkout_url: string };
}
