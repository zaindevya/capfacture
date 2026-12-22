# Technical Conception Document (TCD) — TiersCheck

**Version:** 1.2  
**Date:** December 22, 2026  
**Upstream Reference:** [02-software-requirements.md](02-software-requirements.md) (`SWE-*`)

---

## 1. Architecture Overview & C4 Views

> [!IMPORTANT]
> **Hard Product Scope Boundary:** TiersCheck is an upstream *Solution Compatible* pre-flight SaaS. It is **not** a *Plateforme Agréée (PA)*, does **not** implement XP Z12-013 PA APIs, and does **not** transmit invoices or e-reporting to DGFiP/PPF.

**Regulatory drivers (design inputs):** e-invoice **reception** mandatory for all VAT-liable French businesses since **Sept 1, 2026**; **emission + e-reporting** mandatory for PME/TPE/micro-entreprises from **Sept 1, 2027**; non-compliant emission exposes the issuer to a **€50/invoice fine, capped at €15,000/calendar year** (Loi de finances pour 2026). TiersCheck launches June 2027 (T-90 days).

### 1.1 C4 System Context

```mermaid
flowchart LR
    UserA["TPE/PME User (Browser)"] -->|HTTPS| SaaS["TiersCheck SaaS"]
    UserB["Cabinet Comptable (Browser)"] -->|HTTPS| SaaS
    SaaS -->|HTTPS AIMD 5 req/s| DINUM["DINUM API Recherche d'Entreprises"]
    SaaS -->|HTTPS EU-only| Vertex["Vertex AI EU (europe-west9, Gemini 2.5 Flash)"]
    SaaS -->|HTTPS S3| S3["Scaleway Object Storage (fr-par)"]
    SaaS -->|HTTPS Magic Link| Brevo["Brevo (EU Transactional Email)"]
    SaaS -->|HTTPS Webhooks| Stripe["Stripe Checkout"]
    UserA -.->|Manual .txt upload/download| Chorus["Chorus Pro Annuaire (PPF)"]
    UserB -.->|Manual .txt upload/download| Chorus
```

### 1.2 C4 Container Diagram

```mermaid
flowchart TB
    subgraph Client
        Next["Next.js App Router (TS + Tailwind + shadcn/ui)"]
    end
    subgraph Backend["EU Host (Docker Compose / Scaleway VPS fr-par)"]
        API["FastAPI API (Python 3.12 + uv)"]
        Worker["Procrastinate Worker (Async)"]
        PG[("PostgreSQL 16 (Data + Queue + Cache)")]
        S3[("MinIO / Scaleway S3 (fr-par)")]
    end
    Next -->|REST + SSE| API
    API -->|Enqueue / Read| PG
    API -->|Put/Get Ephemeral Files| S3
    Worker -->|Poll Jobs + Read/Write| PG
    Worker -->|Read/Purge Files| S3
```

---

## 2. Architecture Decision Records (ADRs)

| ID | Decision | Context | Alternatives Rejected | Consequences |
| :--- | :--- | :--- | :--- | :--- |
| `ADR-001` | **Python 3.12 (`uv`) + FastAPI** | Need native `factur-x`, `weasyprint`, `pymupdf`, and `saxonche` libraries. | Node.js / Rust (lacks mature `factur-x` + `saxonche` bindings). | Single-language backend; fast dependency resolution via `uv`. |
| `ADR-002` | **Procrastinate on PostgreSQL 16** | Need async background jobs without extra infra cost. | Redis + Celery (adds memory/ops overhead). | Zero extra broker; ACID job enqueueing alongside business data. |
| `ADR-003` | **Hybrid Gemini 2.5 Flash + Deterministic CGI Rules** | LLMs excel at OCR/extraction but hallucinate legal rules. | Pure LLM auditing (non-deterministic, hard to test). | Gemini extracts structured JSON; Python rule engine evaluates CGI mentions deterministically. |
| `ADR-004` | **`saxonche` (XSLT 2.0) for Schematron** | EN 16931 + `BR-FR-CTC` Schematron requires XSLT 2.0. | `lxml` (XSLT 1.0 only), JVM sidecar (high RAM). | Native C++ Saxon-HE in Python; low memory footprint. |
| `ADR-005` | **30-day Postgres `sirene_cache` + Phase 2 DuckDB/Parquet** | DINUM limits: 7 req/s IP, 30 req/s ASN. | Uncached calls (hits 429), full INSEE Parquet in v1 (heavy). | Absorbs repeat lookups; Phase 2 can add local DuckDB/INSEE Parquet if needed. |
| `ADR-006` | **Dual-layer 24h GDPR Purge** | Strict 24h ephemeral retention (`SWE-SEC-001`). | Manual cron only (risk of orphan S3 objects). | Hourly Procrastinate cron + S3 bucket lifecycle expiration rule (24h). |

---

## 3. Detailed Component Design

### 3.1 Module M1: CSV Cleaner & DINUM Engine (`SWE-CLN-001`..`006`)
1. **Encoding & Delimiter Sanitizer**: Use `polars` for CSV/tabular processing and `fastexcel` (`calamine`) alongside `polars` for `.xls` + `.xlsx` workbook parsing (bounded read up to `MAX_UPLOAD_BYTES = 25 MB`, HTTP `413` on overflow, and hard row cap `MAX_CSV_ROWS = 50,000` via `TooManyRowsError`, HTTP `413`). Probe `UTF-8-BOM`, then `UTF-8`, fallback `CP1252` / `ISO-8859-1`. Sniff delimiter from `{',', ';', '\t', '|'}` over first 20 lines.
2. **Scientific Notation & Padding**: Match `^\d+[.,]\d+[eE]\+\d+$` → parse `Decimal` → format integer string → zero-pad SIREN to 9, SIRET to 14; flag `APPROXIMATE_SIRET`. Because Excel-truncated cells lose trailing digits, `APPROXIMATE_SIRET` rows MUST NOT be queried by SIREN/SIRET directly; route them to Step 5 (Fuzzy Matching, `SWE-CLN-005`) using company name + postal code, retaining the surviving significant digit prefix as a tie-breaker.
3. **Checksums**:
   - **Luhn**: Standard mod-10 on 9-digit SIREN / 14-digit SIRET.
   - **La Poste Exception**: The SIREN `356000000` passes standard Luhn. La Poste *establishment* SIRETs use a modulo-5 digit-sum rule instead, but the **head office `35600000000048` follows standard Luhn** (Luhn sum 30; digit sum 26, so mod-5 would reject it). Rule:

     ```python
     if siret.startswith("356000000") and siret != "35600000000048":
         return sum(int(d) for d in siret) % 5 == 0
     return luhn_valid(siret)
     ```

     *Option (not adopted by default):* `luhn_valid(siret) or (siret.startswith("356000000") and sum(digits) % 5 == 0)`. This also lets legacy pre-2012 La Poste SIRETs (e.g. `35600000000014`) pass the local syntax check, so DINUM can flag them `CLOSED_ENTITY` instead of the row failing as `INVALID_SIRET`.
   - **TVA Intra**: `^FR[0-9A-HJ-NP-Z]{2}\d{9}$` (excluding `O` and `I`) with `(12 + 3 * (int(siren) % 97)) % 97 == key` (for numeric keys). For validated active SIRENs missing a VAT number, compute French TVA intracommunautaire offline: `f"FR{(12 + 3 * (int(siren) % 97)) % 97:02d}{siren}"`.
4. **Two-Phase Free-Tier Quota Protection & AIMD 5 req/s Token-Bucket State Machine** (DINUM hard limits: **7 req/s per IP**, **30 req/s per ASN**):
   - **Phase 1 (100% local, immediate)**: Encoding/delimiter parsing, scientific notation/padding, Luhn/La Poste checksums, TVA validation/computation, and duplicate detection run on `100%` of rows immediately, populating `jobs.total_rows` and `jobs.summary_stats`.
   - **Phase 2 (DINUM gating)**: For unpaid anonymous jobs (`is_unlocked = FALSE`), DINUM API calls (direct lookup + fuzzy match) are strictly capped to the first `100` rows, after which the job transitions to `status = 'PARTIAL_FREE'`. Rows `101+` are enriched only after `is_unlocked = TRUE` (Stripe `checkout.session.completed` webhook or active Cabinet Pack), which re-enqueues the worker to enrich remaining rows and transition to `COMPLETED`.
   - **Establishment-Level SIRET Status & Compliance Hardening**: When a 14-digit SIRET is supplied, check the establishment-level `etat_administratif` (from the matching entry in `matching_etablissements` / `siege`) in addition to the legal unit's `etat_administratif`, flagging closed legal units as `CLOSED_ENTITY`, closed establishments under an active legal unit as `ESTABLISHMENT_CLOSED`, and missing establishments as `ESTABLISHMENT_NOT_FOUND`. Detect `SIREN_SIRET_MISMATCH`, `INVALID_TVA`, `TVA_SIREN_MISMATCH`, and `AMBIGUOUS_MATCH` (tied fuzzy candidates).
   - All outbound DINUM requests MUST include a descriptive `User-Agent` header (e.g., `TiersCheck-Preflight/0.1 (contact@tierscheck.fr)`). A Luhn-valid SIREN returning `0` results (`results: []`) preserves user data and is tagged `NOT_FOUND_OR_NON_DIFFUSIBLE` (never `INVALID_SIREN`).
   - The IP limit is under our control: start at `5.0 req/s`, additive increase `+0.1` per success, ceiling `6.5 req/s` (≥7% headroom below 7 req/s).
   - The ASN limit (30 req/s) is shared with neighboring tenants on the same hosting ASN and **cannot be pre-empted** locally; it surfaces only as HTTP `429`. Mitigation = honor `Retry-After` + multiplicative decrease + 30-day `sirene_cache`.
   - On `429`: sleep `Retry-After` seconds (fallback `2^attempt` s, capped 30 s, if header absent), then `rate = max(RATE_FLOOR, rate * 0.5)` with `RATE_FLOOR = 1.0 req/s` (never below `0.5 req/s`), so a sustained ASN spike cannot decay the bucket toward zero. After 5 consecutive failures for a row, mark it `DINUM_UNAVAILABLE` (job continues; row keeps original user data).

```mermaid
stateDiagram-v2
    [*] --> Steady: rate = 5.0 req/s
    Steady --> Steady: HTTP 200 (rate = min(6.5, rate + 0.1))
    Steady --> Backoff: HTTP 429 Retry-After
    Backoff --> Steady: sleep(Retry-After), rate = max(1.0, rate * 0.5)
    Backoff --> Failed: retries > 5
```

5. **Fuzzy Matching Formula**: `score = 0.7 * jaro_winkler(norm(user_name), norm(dinum_name)) + 0.3 * (1.0 if user_cp == dinum_cp else 0.0)`; accept if `score >= 0.85`. For `APPROXIMATE_SIRET` rows, use the surviving non-truncated digit prefix as a tie-breaker among candidates passing `score >= 0.85`.
6. **Non-Diffusible Preservation**: DINUM omits fully non-diffusible businesses (`statut_diffusion = "N"`) from search responses (`results: []`), while partially diffusible/protected records return `statut_diffusion = "P"` or field sentinels `"[NON-DIFFUSIBLE]"` / `"[PROTÉGÉ]"`. Preserve original user `name` and `address` without overwriting whenever `statut_diffusion in ("N", "P")` or any field contains `"[NON-DIFFUSIBLE]"` / `"[PROTÉGÉ]"` (tagging `"[NON-DIFFUSIBLE]"`), and tag any Luhn-valid SIREN returning `results: []` as `NOT_FOUND_OR_NON_DIFFUSIBLE` (never `INVALID_SIREN`).

```mermaid
sequenceDiagram
    participant W as Procrastinate Worker
    participant DB as PostgreSQL (sirene_cache)
    participant D as DINUM API
    W->>DB: Lookup SIREN (cached_at > now() - 30d)
    alt Cache Hit
        DB-->>W: Return cached payload
    else Cache Miss
        W->>D: GET /search?q=SIREN (AIMD 5 req/s)
        alt HTTP 200
            D-->>W: JSON payload
            W->>DB: Upsert sirene_cache
        else HTTP 429
            D-->>W: Retry-After header
            W->>W: Halve rate, sleep, retry (max 5)
        end
    end
```

### 3.2 Module M2: PPF Annuaire Batch Bridge & Export Presets (`SWE-ANN-001`..`002`, `SWE-EXP-001`)
- **Dual-Cap Chunker (`<= 5,000` lines & `<= 900 KB`)**: Deduplicate valid 9-digit SIRENs, write UTF-8 lines (`\n`), and split into `annuaire_part_N.txt` whenever `line_count == 5000` OR `current_bytes + len(line) > 900 * 1024` (`< 1 MB` Chorus Pro ceiling).
- **Chorus Pro Result Joiner**: Parse Chorus Pro CSV/TXT, index by 9-digit `siren`, left-join `pa_status` and `pa_routing_id` onto `clean_rows`.
- **Local Accounting / PA Export Presets (`backend/app/modules/cleaner/presets.py`, `SWE-EXP-001`)**: Optional `preset` query parameter on `GET /api/v1/jobs/{id}/export` (`format=csv|xlsx`) reshaping cleaned rows **locally only** (zero connection or transmission to any PA or third party):
  - `standard` (default): canonical TiersCheck output.
  - `pennylane`: `;`-delimited UTF-8; headers `Dénomination`, `Numéro de compte`, `SIRET`, `Numéro de TVA intracommunautaire`, `Adresse`, `Code postal`, `Ville`, `Pays`.
  - `tiime`: `;`-delimited UTF-8; headers `Nom`, `SIREN`, `SIRET`, `N° TVA intracommunautaire`, `Adresse`, `Code postal`, `Ville`, `Pays` (check against Tiime's official downloadable template before import).
  - `sage_cegid`: `;`-delimited **UTF-8-BOM** with `QUOTE_ALL`; headers `Raison sociale`, `SIREN`, `SIRET`, `TVA intracommunautaire`, `Code postal`, `Ville`, `Statut PA`.
  - **Safety guarantees**: every cell passes through `_neutralize_formula`; in `.xlsx` exports, identifier columns (`SIREN`, `SIRET`, `Code postal`) are explicitly formatted as Excel text (`@`, `data_type = "s"`) to preserve leading zeros. Unknown `preset` values return HTTP `400` in French.

```mermaid
sequenceDiagram
    participant U as User
    participant API as FastAPI
    participant C as Chorus Pro (Manual)
    U->>API: GET /api/v1/jobs/{id}/export?format=annuaire_txt
    API-->>U: ZIP of .txt chunks (<= 5,000 lines & <= 900 KB each)
    U->>C: Upload .txt on facturation.chorus-pro.gouv.fr
    C-->>U: Download result CSV
    U->>API: POST /api/v1/jobs/{id}/annuaire-import (CSV)
    API-->>U: Updated clean_rows with PA status
```

### 3.3 Module M3: PDF Compliance Auditor (`SWE-AUD-001`..`002`)
- **Text vs Raster**: PyMuPDF extracts text per page. If `len(text.strip()) >= 50`, send text to Gemini 2.5 Flash (`europe-west9`); else render at `200 DPI` PNG and send image.
- **Strict Gemini 2.5 Flash Pydantic Schema**:

```python
class InvoiceExtraction(BaseModel):
    seller_name: str | None
    seller_siren: str | None
    buyer_name: str | None
    buyer_siren: str | None
    billing_address: str | None
    delivery_address: str | None
    operation_nature: Literal["livraison_biens", "prestation_services", "operations_mixtes"] | None
    tva_sur_debits_mention: bool
    invoice_number: str | None
    issue_date: str | None
    due_date: str | None
    total_ht: float | None
    total_tva: float | None
    total_ttc: float | None
    late_penalty_mention: bool
    recovery_40_eur_mention: bool
```

- **Deterministic CGI Rule Table**:

| Criterion | Legal Basis | `GREEN` | `AMBER` | `RED` |
| :--- | :--- | :--- | :--- | :--- |
| Buyer 9-digit SIREN | Art. 242 nonies A CGI | Valid 9-digit Luhn SIREN | — | Missing or invalid |
| Delivery Address | Art. 242 nonies A CGI | Present when goods & distinct | Unclear if goods delivered | Missing when distinct |
| Operation Nature | Art. 242 nonies A CGI | Explicit (*biens/services/mixtes*) | — | Missing |
| *TVA d'après les débits* | Art. 242 nonies A CGI | Explicitly present | Services/mixtes & absent (verify) | **Never RED** for absence |
| Legacy B2B Mentions | Art. L441-9 C. com. | All present (HT/TVA/TTC, 40€, etc.) | Partial | Missing mandatory |

### 3.4 Module M4: Factur-X 1.10 Engine (`SWE-FTX-001`..`002`)
- **Normative Baseline**: **Factur-X 1.10 / ZUGFeRD 2.6** (published Dec 8, 2026) and **AFNOR XP Z12-012 v1.5 / XP Z12-014 v1.5** (published Dec 10, 2026).
- **Generator**: HTML → PDF via `weasyprint`, UN/CEFACT CII XML (`EN 16931`), embed as `factur-x.xml` in PDF/A-3 via `factur-x`.
- **3-Stage Validator**: Container check → CII XSD → `saxonche` XSLT 2.0 Schematron (`EN 16931` + `EXTENDED-CTC-FR` + `BR-FR-CTC`) → French error translator. Pin FNFE-MPE's compiled XSL/Schematron artifacts (`v1.4.4`, upgrading to `v1.5` in Jan 2027) in versioned repository assets (`backend/assets/schematron/`).

```mermaid
sequenceDiagram
    participant API as FastAPI
    participant V as M4 Validator
    API->>V: Validate PDF/A-3 bytes
    V->>V: Stage 1: Check factur-x.xml in PDF/A-3
    V->>V: Stage 2: Validate CII XSD
    V->>V: Stage 3: saxonche XSLT 2.0 (EN 16931 + BR-FR-CTC)
    V-->>API: Valid / Invalid + French error list
```

---

## 4. Physical Data Model & Retention Architecture

```mermaid
erDiagram
    workspaces ||--o{ users : contains
    workspaces ||--o{ client_folders : organizes
    workspaces ||--o{ jobs : owns
    client_folders ||--o{ jobs : groups
    jobs ||--o{ clean_rows : contains
    jobs ||--o{ audit_reports : produces
    workspaces {
        uuid id PK
        text name
        text pass_tier
        text logo_s3_key
        timestamptz expires_at
    }
    users {
        uuid id PK
        uuid workspace_id FK
        text email
    }
    client_folders {
        uuid id PK
        uuid workspace_id FK
        text company_name
        char9 siren
        timestamptz created_at
    }
    jobs {
        uuid id PK
        uuid workspace_id FK
        uuid client_folder_id FK
        text anon_session_token
        text job_type
        text status
        int total_rows
        int processed_rows
        jsonb summary_stats
        boolean is_unlocked
        timestamptz expires_at
    }
    clean_rows {
        bigint id PK
        uuid job_id FK
        int row_index
        char9 matched_siren
        text status
    }
    sirene_cache {
        char9 siren PK
        jsonb payload
        char1 statut_diffusion
        timestamptz cached_at
    }
```

```sql
CREATE TABLE workspaces (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name TEXT NOT NULL,
    pass_tier TEXT NOT NULL DEFAULT 'NONE',
    logo_s3_key TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    expires_at TIMESTAMPTZ
);

CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    workspace_id UUID NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
    email TEXT UNIQUE NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE magic_links (
    token_hash TEXT PRIMARY KEY,
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    expires_at TIMESTAMPTZ NOT NULL
);

CREATE TABLE client_folders (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    workspace_id UUID NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
    company_name TEXT NOT NULL,
    siren CHAR(9),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_client_folders_workspace ON client_folders(workspace_id);

CREATE TABLE jobs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    workspace_id UUID REFERENCES workspaces(id) ON DELETE CASCADE,
    client_folder_id UUID REFERENCES client_folders(id) ON DELETE SET NULL,
    anon_session_token TEXT,
    job_type TEXT NOT NULL CHECK (job_type IN ('CSV_CLEAN', 'PDF_AUDIT', 'FACTURX_GEN', 'FACTURX_VAL')),
    status TEXT NOT NULL DEFAULT 'PENDING' CHECK (status IN ('PENDING', 'RUNNING', 'PARTIAL_FREE', 'COMPLETED', 'FAILED')),
    progress_pct INT NOT NULL DEFAULT 0,
    total_rows INT NOT NULL DEFAULT 0,
    processed_rows INT NOT NULL DEFAULT 0,
    summary_stats JSONB NOT NULL DEFAULT '{}',
    is_unlocked BOOLEAN NOT NULL DEFAULT FALSE,
    input_s3_key TEXT,
    output_s3_key TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    expires_at TIMESTAMPTZ NOT NULL DEFAULT (now() + INTERVAL '24 hours'),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now() -- worker heartbeat (Alembic 0002), bumped on every UPDATE
);

CREATE INDEX idx_jobs_expires_at ON jobs(expires_at);
CREATE INDEX idx_jobs_running_updated_at ON jobs(updated_at) WHERE status = 'RUNNING'; -- stale-job recovery
CREATE INDEX idx_jobs_anon_token ON jobs(anon_session_token) WHERE anon_session_token IS NOT NULL;
CREATE INDEX idx_jobs_workspace ON jobs(workspace_id) WHERE workspace_id IS NOT NULL;
CREATE INDEX idx_jobs_client_folder ON jobs(client_folder_id) WHERE client_folder_id IS NOT NULL;
ALTER TABLE jobs ADD CONSTRAINT jobs_tenant_chk
    CHECK (workspace_id IS NOT NULL OR anon_session_token IS NOT NULL);

CREATE TABLE clean_rows (
    id BIGSERIAL PRIMARY KEY,
    job_id UUID NOT NULL REFERENCES jobs(id) ON DELETE CASCADE,
    row_index INT NOT NULL,
    matched_siren CHAR(9),
    raw_data JSONB NOT NULL,
    enriched_data JSONB,
    status TEXT NOT NULL,
    UNIQUE (job_id, row_index)
);
CREATE INDEX idx_clean_rows_job_siren ON clean_rows(job_id, matched_siren);

CREATE TABLE audit_reports (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    job_id UUID NOT NULL REFERENCES jobs(id) ON DELETE CASCADE,
    extracted_json JSONB NOT NULL,
    rule_results JSONB NOT NULL,
    report_s3_key TEXT
);

CREATE TABLE sirene_cache (
    siren CHAR(9) PRIMARY KEY,
    payload JSONB NOT NULL,
    statut_diffusion CHAR(1) NOT NULL,
    cached_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE stripe_events (
    event_id TEXT PRIMARY KEY,
    processed_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
```

### 4.1 Dual-Layer 24-Hour Purge (`ADR-006`, `SWE-SEC-001`)

**Layer 1 — Application purge (hourly Procrastinate periodic task, `0 * * * *`):**

```sql
-- 1. Collect S3 keys of expired jobs (deleted from S3 first, then DB)
SELECT input_s3_key, output_s3_key FROM jobs WHERE expires_at < now();
SELECT report_s3_key FROM audit_reports a JOIN jobs j ON j.id = a.job_id WHERE j.expires_at < now();
-- 2. After successful S3 DeleteObjects: cascade removes clean_rows + audit_reports
DELETE FROM jobs WHERE expires_at < now();
-- 3. Expired magic links
DELETE FROM magic_links WHERE expires_at < now();
```

**Idempotency:** S3 `NoSuchKey` / HTTP `404` on delete is treated as success (Layer 2 may have expired the object first), so the DB delete always proceeds. Any other S3 error skips that job's DB delete and retries on the next hourly run.

Worst-case retention for Layer 1 = 24 h + 1 h cron interval; the API additionally returns HTTP `410 Gone` for any job with `expires_at < now()` regardless of purge state.

**Layer 2 — Storage-level backstop (S3 bucket lifecycle rule on `tierscheck-ephemeral`, Scaleway `fr-par` / MinIO locally):**

```json
{"Rules": [{"ID": "purge-24h", "Status": "Enabled", "Filter": {"Prefix": ""}, "Expiration": {"Days": 1}}]}
```

Layer 2 deletes any object orphaned by a Layer 1 failure (crash, DB rollback). Cabinet logos live in a **separate** non-expiring bucket (`tierscheck-branding`) so they are not purged. `sirene_cache` holds only public SIRENE data (no customer payloads) and uses its own 30-day TTL.

---

## 5. API & Event Contracts

| Method | Path | Auth | Request / Response Shape | Status Codes |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/health` | Public | `{"status": "ok", "database": "ok"}` | `200`, `503` |
| `POST` | `/api/v1/jobs/csv` | Cookie / JWT | Multipart `.csv/.xlsx/.xls` (`<= 25 MB`) → `{"job_id": "uuid"}` | `202`, `400`, `413`, `429` |
| `GET` | `/api/v1/jobs/{id}/events` | Cookie / JWT | SSE `{"progress": 45, "processed_rows": 450, "total_rows": 1000, "status": "RUNNING", "eta_seconds": 12}` | `200`, `404`, `410` |
| `GET` | `/api/v1/jobs/{id}/preview` | Cookie / JWT | `{"status": "PARTIAL_FREE", "rows": [...], "total_rows": 500, "summary_stats": {...}, "is_unlocked": false}` | `200`, `404`, `410` |
| `GET` | `/api/v1/jobs/{id}/export` | Cookie / JWT | Full CSV/Excel or M2 `.txt` ZIP (`format=csv\|xlsx\|annuaire_txt`, `preset=standard\|pennylane\|tiime\|sage_cegid`) | `200`, `400`, `402`, `404`, `410`, `422` |
| `POST` | `/api/v1/jobs/{id}/annuaire-import` | Cookie / JWT | Multipart Chorus Pro CSV → `{"matched": 420}` | `200`, `400`, `402`, `404` |
| `DELETE` | `/api/v1/jobs/{id}` | Cookie / JWT | Immediate 1-click GDPR purge of S3 objects + DB rows | `204`, `404` |
| `POST` | `/api/v1/jobs/pdf-audit` | Cookie / JWT | Multipart `.pdf` (`<= 10 MB`, `<= 20` pages) → `{"job_id": "uuid"}` | `202`, `400`, `402`, `429` |
| `GET` | `/api/v1/jobs/{id}/audit` | Cookie / JWT | Structured JSON scorecard (`overall_score`, `rules[]`, `status`) | `200`, `404`, `410` |
| `GET` | `/api/v1/jobs/{id}/audit/report` | Cookie / JWT | White-label or standard PDF audit report stream | `200`, `404`, `409`, `410` |
| `POST` | `/api/v1/facturx/generate` | Cookie / JWT | Structured invoice JSON → PDF/A-3 stream | `200`, `422`, `429` |
| `POST` | `/api/v1/facturx/validate` | Cookie / JWT | Multipart `.pdf` / `.xml` → `{"valid": false, "errors": [...]}` | `200`, `422`, `429` |
| `POST` | `/api/v1/billing/checkout` | Cookie / JWT | `{"tier": "PME_PASS" \| "CABINET_PASS", "job_id"?: "uuid"}` → `{"checkout_url": "..."}` | `200`, `401`, `404`, `409`, `503` |
| `POST` | `/api/v1/webhooks/stripe` | Stripe-Sig | Signed `checkout.session.completed` / `async_payment_succeeded` | `200`, `400`, `500` |
| `POST` | `/api/v1/auth/magic-link` | Public | `{"email": "..."}` → sends 15-min Brevo link | `202`, `429` |
| `POST` | `/api/v1/auth/verify` | Public | `{"token": "..."}` → sets HttpOnly JWT cookie | `200`, `400`, `401` |
| `GET` | `/api/v1/auth/me` | JWT | Current user & workspace (`pass_tier`, `has_logo`, `expires_at`) | `200`, `401` |
| `POST` | `/api/v1/auth/logout` | JWT | Clears Cabinet auth cookie | `200` |
| `GET` | `/api/v1/cabinet/folders` | JWT (Cabinet) | List isolated client folders + recent 24h jobs | `200`, `401`, `403` |
| `POST` | `/api/v1/cabinet/folders` | JWT (Cabinet) | Create isolated client folder (`company_name`, `siren`?) | `201`, `401`, `403`, `422` |
| `POST` | `/api/v1/cabinet/workspace/branding` | JWT (Cabinet) | Multipart PNG/JPEG logo (`<= 2 MB`) → `tierscheck-branding` S3 | `200`, `400`, `401`, `403` |

### 5.1 End-to-End Job Lifecycle (`jobs.status`)

```mermaid
stateDiagram-v2
    [*] --> PENDING: POST /api/v1/jobs/csv
    PENDING --> RUNNING: Worker picks up job
    RUNNING --> PARTIAL_FREE: 100% local checks + 100 DINUM rows (total > 100, is_unlocked = FALSE)
    PARTIAL_FREE --> RUNNING: Stripe checkout.session.completed (is_unlocked = TRUE, rows 101+)
    RUNNING --> COMPLETED: All rows enriched (GET /export -> 200)
    RUNNING --> FAILED: Unrecoverable worker error
    PARTIAL_FREE --> EXPIRED: 24h TTL (410 Gone + dual purge)
    COMPLETED --> EXPIRED: 24h TTL (410 Gone + dual purge)
    FAILED --> EXPIRED: 24h TTL (410 Gone + dual purge)
    EXPIRED --> [*]
```

---

## 6. Security, GDPR & Threat Model

- **Anonymous Sessions**: HMAC-SHA256 signed `HttpOnly; Secure; SameSite=Lax` cookie (`anon_session_token`).
- **Cabinet Auth**: Passwordless magic-link via Brevo (15-minute single-use SHA-256 hashed token in `magic_links`).
- **Tenant Isolation**: Every query filters by `workspace_id` or `anon_session_token`; cross-tenant access returns `404`.
- **Ephemeral Storage (dual 24h purge)**: Hourly worker purge + S3 lifecycle `Expiration: 1 day` (see §4.1). Logs record `job_id`, counts and durations only — never file contents, SIRENs or names.
- **Non-Diffusible Protection**: Rows with `statut_diffusion ∈ {N, P}` keep user-supplied fields and are tagged `[NON-DIFFUSIBLE]`; masked DINUM fields are never written over user data or displayed.
- **LLM Privacy & Prompt Injection**: Vertex AI EU (`europe-west9`) with zero data retention and zero training; strict Pydantic JSON schema output prevents prompt-injection execution; CSV client rows are never sent to LLMs.

---

## 7. Deployment Topology, Observability & FinOps

- **Local R&D (`v1.0-RD`)**: `docker-compose.yml` on macOS M4 (Postgres 16 + MinIO) = **€0/month**.
- **Production (`v1.0-Launch`)**: EU VPS (Scaleway/Hetzner `fr-par`, 4 GB RAM, **€6–€15/month**) + Scaleway S3 `fr-par` (< €1/month).
- **Observability**: Structured JSON logs (`job_id`, `module`, `duration_ms`, `status`), `/health` endpoint.
- **Estimated Unit Cost per Job**: CSV Clean (`~€0.00` via free DINUM API), PDF Audit (`~€0.002` Gemini 2.5 Flash), Factur-X (`~€0.00` local compute).

---

## 8. `SWE-*` → Architecture Traceability Matrix

| `SWE-ID` (Doc 2) | Owning Module | DB Table(s) | API Endpoint(s) | Test Layer |
| :--- | :--- | :--- | :--- | :--- |
| `SWE-CLN-001` | `cleaner` (M1) | `jobs`, `clean_rows` | `POST /api/v1/jobs/csv` | Unit |
| `SWE-CLN-002` | `cleaner` (M1) | `clean_rows` | `POST /api/v1/jobs/csv` | Unit |
| `SWE-CLN-003` | `cleaner` (M1) | `clean_rows` | `POST /api/v1/jobs/csv` | Unit |
| `SWE-CLN-004` | `cleaner` (M1) | `jobs`, `sirene_cache` | `GET /api/v1/jobs/{id}/events` | Integration |
| `SWE-CLN-005` | `cleaner` (M1) | `clean_rows`, `sirene_cache` | `GET /api/v1/jobs/{id}/preview` | Unit |
| `SWE-CLN-006` | `cleaner` (M1) | `clean_rows`, `sirene_cache` | `GET /api/v1/jobs/{id}/preview` | Unit |
| `SWE-ANN-001` | `cleaner` (M2) | `clean_rows` | `GET /api/v1/jobs/{id}/export` | Unit |
| `SWE-ANN-002` | `cleaner` (M2) | `clean_rows` | `POST /api/v1/jobs/{id}/annuaire-import` | Integration |
| `SWE-EXP-001` | `cleaner/presets` (M2) | `clean_rows` | `GET /api/v1/jobs/{id}/export` | Unit |
| `SWE-AUD-001` | `auditor` (M3) | `jobs`, `audit_reports` | `POST /api/v1/jobs/pdf-audit` | Integration |
| `SWE-AUD-002` | `auditor` (M3) | `audit_reports` | `GET /api/v1/jobs/{id}/audit`, `GET /api/v1/jobs/{id}/audit/report` | Unit |
| `SWE-FTX-001` | `facturx` (M4) | `jobs` | `POST /api/v1/facturx/generate` | Integration |
| `SWE-FTX-002` | `facturx` (M4) | `jobs` | `POST /api/v1/facturx/validate` | Unit |
| `SWE-WRK-001` | `api` (M5) | `jobs`, `stripe_events` | `POST /api/v1/billing/checkout`, `POST /api/v1/webhooks/stripe` | Integration |
| `SWE-WRK-002` | `api` (M5) | `workspaces`, `users`, `client_folders` | `POST /api/v1/auth/magic-link`, `/api/v1/cabinet/*` | Integration |
| `SWE-NFR-001` | `frontend` / `api` | — | All endpoints | Manual |
| `SWE-NFR-002` | `api` | `jobs` | `GET /api/v1/jobs/{id}/events` | Integration |
| `SWE-NFR-003` | `infra` | — | `/health` | Manual |
| `SWE-NFR-004` | `frontend` | — | — | Manual |
| `SWE-SEC-001` | `worker` / `infra` | `jobs` | `DELETE /api/v1/jobs/{id}`, hourly purge + S3 lifecycle | Integration |
| `SWE-SEC-002` | `api` | `workspaces`, `jobs` | All endpoints | Security Audit |

## Production Hardening Addendum (Pre-Prod Audit)

- **Init order (prod compose)**: a one-shot `migrate` service runs `alembic upgrade head` then `python -m app.worker.ensure_schema` (applies the Procrastinate schema only if `procrastinate_jobs` is absent, because `procrastinate schema --apply` is not re-runnable). `backend` and `worker` start only after it completes successfully. The worker runs with `--concurrency 4` and a `procrastinate healthchecks` container healthcheck.
- **Fail-closed config** (`APP_ENV=production`): startup aborts on mock LLM, missing `GCP_PROJECT_ID`, default MinIO credentials / `localhost` S3 endpoint, or empty Stripe keys.
- **Rate limiting** (in-memory sliding window per API process, client IP = right-most `X-Forwarded-For` set by Caddy): magic-link 5 / 15 min per IP and 3 / 15 min per e-mail; PDF audit 3 / h per IP (non-paid); free/anonymous CSV upload 5 / 24 h per IP; paid CSV upload and `/facturx/*` 20 / 15 min per IP; HTTP `429` + `Retry-After`. Disable with `RATE_LIMIT_ENABLED=false` (tests only).
- **PDF audit quotas**: `1` live audit for anonymous/FREE workspaces (serialized by a row lock on `workspaces` or `pg_advisory_xact_lock` on the anonymous token), `10` live audits for active `PME` workspaces (`402` on 11th), unlimited for active `CABINET` workspaces.
- **Billing**: `PME_PASS` (€49 excl. VAT) and `CABINET_PASS` (€299 excl. VAT) both require magic-link auth; checkout is rejected with `409` when an optional `job_id` has < 2 h left, when a workspace already has an active `PME`/`CABINET` pass (`PME_PASS`), or when a `CABINET` pass is already active (`CABINET_PASS`); active `PME` workspaces may upgrade to `CABINET`. Webhook handles `checkout.session.completed` (paid) and `checkout.session.async_payment_succeeded`; an expired/missing job at payment time is marked `FAILED` and a `CRITICAL` `EXPIRED_AT_PAYMENT` log is emitted for refund follow-up; if enqueueing fails the `stripe_events` row is deleted and HTTP `500` is returned so Stripe retries. Pass expiry is `max(CABINET_PASS_EXPIRY, now + 30 d)`; checkout is closed (`503`) once the configured end date is < 30 days away.
- **Worker**: CSV and PDF jobs are deferred with a per-job Procrastinate `lock` (no overlapping runs) via a **shared Procrastinate async connection pool** (`with_procrastinate_app`). `DINUM_UNAVAILABLE` rows keep `dinum_enriched = false`. Jobs with `<= 100` rows auto-unlock and complete immediately. Before writing `PARTIAL_FREE` on `> 100`-row jobs, the job is re-read `FOR UPDATE`; if it became unlocked meanwhile, the same run continues with rows `100..N`. A periodic `recover_stale_jobs` task (every 10 min) re-enqueues (max 2 attempts) or fails jobs `RUNNING` for > 30 min (`updated_at` heartbeat).
- **Upload & Row Caps**: Uploads use bounded streaming reads capped at `MAX_UPLOAD_BYTES` (`25 MB`) and CSV/Excel parsing enforces `MAX_CSV_ROWS` (`50,000` rows, `TooManyRowsError` → HTTP `413`).
- **Frontend Packaging & SEO Hub**: The Next.js production Docker image copies `public/` static assets (including `/samples/clients_exemple.csv`). App Router includes `sitemap.ts`, `robots.ts`, and 4 high-intent French SEO landing pages (`/nettoyer-fichier-clients-siren`, `/annuaire-ppf-chorus-pro`, `/audit-mentions-obligatoires-facture-2027`, `/validateur-factur-x-gratuit`).
- **SSE**: `/jobs/{id}/events` never holds a pooled DB session across the stream; each poll tick uses its own short-lived session.
