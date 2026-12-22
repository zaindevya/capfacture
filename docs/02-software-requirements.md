# Software Requirements Specification (SRS) — TiersCheck

**Version:** 1.2  
**Date:** December 22, 2026  
**Standard:** ISO/IEC/IEEE 29148 + SMART  
**Upstream Reference:** [01-cahier-des-charges.md](01-cahier-des-charges.md) (`SYS-*`)

---

## 1. Introduction & Traceability Convention

This Software Requirements Specification (SRS) derives atomic, testable, SMART software requirements (`SWE-*`) from the System Requirements (`SYS-*`) defined in Doc 1 for **TiersCheck** (repository: `facture-preflight`).

> [!IMPORTANT]
> **Hard Product Scope Boundary:** TiersCheck is an upstream *Solution Compatible* pre-flight SaaS. It is **not** a *Plateforme Agréée (PA)*, does **not** connect to XP Z12-013 PA APIs, does **not** transmit invoices to DGFiP/PPF or counterparty PAs, and does **not** perform e-reporting.

### Regulatory Context (from Doc 1)
- **Sept 1, 2026 (in force):** mandatory e-invoice **reception** for all VAT-liable French businesses; emission + e-reporting for GE/ETI.
- **Sept 1, 2027:** mandatory **emission** + e-reporting for PME/TPE/micro-entreprises.
- **Sanction (Loi de finances pour 2026):** **€50 per non-compliant invoice**, capped at **€15,000 per calendar year**.

### Traceability & Milestone Convention
- **ID Format:** `SWE-<MODULE>-<NNN>` where `<MODULE>` ∈ `{CLN, ANN, EXP, AUD, FTX, WRK, NFR, SEC}`.
- **Parent Link:** Every `SWE-*` card explicitly declares `Parent SYS-ID(s)` from Doc 1.
- **Milestones:** `v1.0-RD` (personal R&D, Dec 2026 – May 2027, €0–€15/mo) and `v1.0-Launch` (commercial launch, June 2027).

---

## 2. External Interface Requirements

| Interface | Protocol / Format | Constraints & SLA |
| :--- | :--- | :--- |
| **DINUM API Recherche d'Entreprises** | HTTPS REST (`GET https://recherche-entreprises.api.gouv.fr/search`) | Unauthenticated; requires descriptive `User-Agent` header (`TiersCheck-Preflight/0.1 (contact@tierscheck.fr)`); hard rate limits of **7 req/s per IP** and **30 req/s per ASN**; must honor HTTP `429 Retry-After`. Fully non-diffusible businesses (`statut_diffusion = "N"`) are omitted (`results: []`), while `statut_diffusion = "P"` or `"[NON-DIFFUSIBLE]"` / `"[PROTÉGÉ]"` sentinels appear on partially diffusible/protected records. |
| **Chorus Pro PPF Annuaire Bridge** | Manual file export/import (`.txt` / `.csv`) | Exported UTF-8 `.txt` chunks enforcing **both `<= 5,000 SIRENs per file` and `<= 900 KB`** (`< 1 MB` Chorus Pro ceiling), 1 verified 9-digit SIREN per line, for manual upload on `facturation.chorus-pro.gouv.fr` and result CSV re-import. |
| **EU-Resident LLM Endpoint** | HTTPS JSON (Vertex AI EU `europe-west9` / `europe-west1`) | Zero data retention, zero model training on customer payloads, strict structured JSON output schema, `<= 30 s` timeout per page. |
| **Stripe Checkout & Webhooks** | HTTPS REST + signed webhook (`Stripe-Signature`) | HMAC-SHA256 signature verification; idempotent `checkout.session.completed` handling (`v1.0-Launch`, June 2027). |
| **Browser Upload & SSE Progress** | HTTPS Multipart Upload + Server-Sent Events (`text/event-stream`) | Emits progress events every `<= 2 s` or `5%` increment; supports automatic client reconnection. |

---

## 3. Functional Software Requirements by Module

### 3.1 Module M1: CSV/Excel Cleaner & DINUM Engine (`SWE-CLN-*`)

- **ID**: `SWE-CLN-001`
- **Parent SYS-ID(s)**: `SYS-FUNC-001`
- **Priority**: `MUST`
- **Statement**: The CSV/Excel Ingestion Engine shall accept `.csv`, `.xlsx`, and `.xls` files up to `25 MB` and `50,000` rows, auto-detect character encoding (`UTF-8-BOM`, `UTF-8`, `CP1252`, `ISO-8859-1`) and delimiter (`,`, `;`, `\t`, `|`), and map identification columns (`SIREN`, `SIRET`, `TVA`, `raison_sociale`, `adresse`, `code_postal`) within `<= 3 s` for `10,000` rows (`v1.0-RD`).
- **Verification Method**: `Unit Test`
- **Acceptance Criteria (Given / When / Then)**:
  - *Given* a `CP1252` semicolon-delimited CSV with French accents (`é, à, ç`), *When* ingested, *Then* all rows decode without `UnicodeDecodeError` or replacement characters (``).
  - *Given* a file exceeding `25 MB` or with a `.pdf` extension, *When* uploaded to the CSV endpoint, *Then* the API rejects it with HTTP `400` (or `413` on streaming body cap) and a French error message.
  - *Given* a CSV or Excel file containing more than `50,000` data rows, *When* ingested, *Then* the API rejects it with HTTP `413` and a French error message.

- **ID**: `SWE-CLN-002`
- **Parent SYS-ID(s)**: `SYS-FUNC-002`
- **Priority**: `MUST`
- **Statement**: The Identifier Sanitizer shall convert Excel scientific-notation strings (matching `^\d+[.,]\d+[eE]\+\d+$`, e.g., `7,32829E+13`) into integer digit strings, restore stripped leading zeros by left-padding SIREN to `9` digits and SIRET to `14` digits, and strip whitespace/hyphens in `<= 200 ms` per `1,000` rows (`v1.0-RD`). Because Excel scientific-notation cells lose trailing digits, converted values shall be flagged `APPROXIMATE_SIRET`, MUST NOT be queried by SIREN/SIRET directly against DINUM, and shall be routed to fuzzy matching (`SWE-CLN-005`) using company name + postal code with the surviving digit prefix as a tie-breaker.
- **Verification Method**: `Unit Test`
- **Acceptance Criteria (Given / When / Then)**:
  - *Given* a SIRET cell containing `"7,32829E+13"`, *When* sanitized, *Then* it is converted to a 14-digit string, flagged `APPROXIMATE_SIRET`, excluded from direct SIREN/SIRET lookup, and routed to fuzzy matching (`SWE-CLN-005`) using company name + postal code with the surviving digit prefix as a tie-breaker.
  - *Given* an 8-digit SIREN `"55203253"` (stripped leading zero), *When* sanitized, *Then* it is left-padded to `"055203253"`.

- **ID**: `SWE-CLN-003`
- **Parent SYS-ID(s)**: `SYS-FUNC-003`
- **Priority**: `MUST`
- **Statement**: The Checksum Validator shall validate every 9-digit SIREN and 14-digit SIRET using the Luhn mod-10 algorithm, apply the La Poste modulo-5 digit-sum rule (`sum(digits) % 5 == 0`) to 14-digit SIRETs whose first 9 digits are `356000000` **except the head office `35600000000048`, which follows standard Luhn**, detect `SIREN_SIRET_MISMATCH` when both SIREN and SIRET are provided with different 9-digit prefixes, validate French VAT numbers (`^FR[0-9A-HJ-NP-Z]{2}\d{9}$`, excluding `O` and `I`, flagging `INVALID_TVA` or `TVA_SIREN_MISMATCH`), and compute French TVA intracommunautaire offline (`FR` + zero-padded `(12 + 3 * (siren % 97)) % 97` + `siren`, marked as theoretical) for validated active SIRENs missing a VAT number in `<= 50 ms` per `1,000` rows (`v1.0-RD`).
- **Verification Method**: `Unit Test`
- **Acceptance Criteria (Given / When / Then)**:
  - *Given* a La Poste establishment SIRET starting with `356000000` whose digit sum is divisible by 5, *When* validated, *Then* it passes validation despite failing standard Luhn.
  - *Given* the La Poste head-office SIRET `35600000000048` (digit sum 26, Luhn-valid), *When* validated, *Then* it passes via standard Luhn and is **not** rejected by the modulo-5 rule.
  - *Given* a 9-digit SIREN failing Luhn, *When* validated, *Then* the row is flagged `INVALID_SIREN` and skipped from direct SIREN lookup.
  - *Given* a validated active SIREN `"732829320"` with a blank VAT cell, *When* processed, *Then* `"FR44732829320"` is computed offline (`(12 + 3 * (732829320 % 97)) % 97 = 44`).
  - *Given* a VAT number containing `"O"` or `"I"` in the 2-character key (e.g., `"FRO1732829320"`), *When* validated, *Then* it fails regex validation.

- **ID**: `SWE-CLN-004`
- **Parent SYS-ID(s)**: `SYS-FUNC-004`, `SYS-NFR-002`
- **Priority**: `MUST`
- **Statement**: The DINUM Enrichment Worker shall execute all local checks (encoding, Luhn/La Poste, scientific notation, TVA validation/computation, duplicate detection) on `100%` of rows immediately, query the local 30-day `sirene_cache` first and, on cache miss, call the DINUM API with a descriptive `User-Agent` header (e.g., `TiersCheck-Preflight/0.1 (contact@tierscheck.fr)`) under an adaptive AIMD token-bucket rate limiter initialized at `5.0 req/s` (hard-capped `< 7 req/s` IP limit), honoring HTTP `429 Retry-After` with up to `5` retries. For unpaid anonymous jobs (`is_unlocked = FALSE`), outbound DINUM API enrichment shall be strictly capped to the first `100` rows and the job shall transition to `PARTIAL_FREE`; rows `101+` shall be enriched only after `is_unlocked = TRUE` (Stripe webhook or active Cabinet Pack). When a 14-digit SIRET is supplied, the worker shall check the establishment-level `etat_administratif` in addition to the legal unit's status, flagging closed legal units as `CLOSED_ENTITY`, closed establishments under an active legal unit as `ESTABLISHMENT_CLOSED`, and missing establishments as `ESTABLISHMENT_NOT_FOUND`. Ambiguous fuzzy matches with tied top scores shall be flagged `AMBIGUOUS_MATCH`. A Luhn-valid SIREN returning `0` results (`results: []`) shall preserve user data and be tagged `NOT_FOUND_OR_NON_DIFFUSIBLE` (not `INVALID_SIREN`) (`v1.0-RD`).
- **Verification Method**: `Integration Test`
- **Acceptance Criteria (Given / When / Then)**:
  - *Given* `100` uncached valid SIRENs on an unlocked job, *When* enriched, *Then* outbound DINUM requests stay `<= 6.5 req/s` and closed establishments are tagged `CLOSED_ENTITY`.
  - *Given* an unpaid anonymous job (`is_unlocked = FALSE`) with `500` rows, *When* processed, *Then* local checks run on all `500` rows immediately, DINUM API calls are strictly capped to the first `100` rows, and the job transitions to `PARTIAL_FREE` until unlocked.
  - *Given* DINUM returns HTTP `429` with `Retry-After: 2`, *When* received, *Then* the worker pauses for `>= 2 s`, halves its token rate, and retries without failing the job.

- **ID**: `SWE-CLN-005`
- **Parent SYS-ID(s)**: `SYS-FUNC-005`
- **Priority**: `MUST`
- **Statement**: The Fuzzy Matcher shall query DINUM by normalized company name and postal code for rows with missing, invalid, or `APPROXIMATE_SIRET` SIREN/SIRET (using the surviving non-truncated digit prefix as a tie-breaker), compute a composite similarity score (`>= 0.85` threshold), and attach the candidate SIREN with confidence score (`0.00`–`1.00`) (`v1.0-RD`).
- **Verification Method**: `Unit Test`
- **Acceptance Criteria (Given / When / Then)**:
  - *Given* a row with missing SIREN, name `"SARL BOULANGERIE DUPONT"`, and postal code `"75011"`, *When* matched against DINUM results, *Then* a candidate with score `>= 0.85` is attached as `FUZZY_MATCH`.
  - *Given* no candidate reaches `0.85`, *When* evaluated, *Then* the row is tagged `UNRESOLVED` without auto-assigning a SIREN.

- **ID**: `SWE-CLN-006`
- **Parent SYS-ID(s)**: `SYS-FUNC-004`, `SYS-SEC-003`
- **Priority**: `MUST`
- **Statement**: The Non-Diffusible Guard shall preserve all original user-supplied company name and address fields without overwriting whenever DINUM returns `statut_diffusion` ∈ `{"N", "P"}` or any field contains `"[NON-DIFFUSIBLE]"` or `"[PROTÉGÉ]"` (tagging the row `"[NON-DIFFUSIBLE]"`), and when a Luhn-valid SIREN returns `results: []` (including fully non-diffusible `statut_diffusion = "N"` businesses omitted by DINUM), it shall preserve user data and tag the row `NOT_FOUND_OR_NON_DIFFUSIBLE` (never `INVALID_SIREN`) (`v1.0-RD`).
- **Verification Method**: `Unit Test`
- **Acceptance Criteria (Given / When / Then)**:
  - *Given* a DINUM response with `statut_diffusion = "P"` or a field containing `"[NON-DIFFUSIBLE]"` / `"[PROTÉGÉ]"`, *When* merged, *Then* the user's original name and address remain untouched and status is `"[NON-DIFFUSIBLE]"`.
  - *Given* a Luhn-valid SIREN returning `results: []` from DINUM, *When* processed, *Then* user data is preserved and status is `NOT_FOUND_OR_NON_DIFFUSIBLE` (not `INVALID_SIREN`).
  - *Given* `statut_diffusion = "O"` with no sentinel strings, *When* merged, *Then* official DINUM fields populate the enriched columns.

---

### 3.2 Module M2: PPF Annuaire Batch Bridge (`SWE-ANN-*`)

- **ID**: `SWE-ANN-001`
- **Parent SYS-ID(s)**: `SYS-FUNC-006`
- **Priority**: `MUST`
- **Statement**: The Annuaire Export Generator shall deduplicate all valid 9-digit SIRENs from a cleaned job and write UTF-8 `.txt` files (`1` SIREN per line) with each chunk strictly enforcing **both `<= 5,000 SIRENs per file` and `<= 900 KB`** (`< 1 MB` Chorus Pro ceiling) in `<= 1 s` per `50,000` SIRENs (`v1.0-RD`).
- **Verification Method**: `Unit Test`
- **Acceptance Criteria (Given / When / Then)**:
  - *Given* `120,000` unique valid SIRENs, *When* exported, *Then* the generator produces `24` `.txt` files, each `<= 5,000` lines and `<= 900 KB`, with zero duplicates.
  - *Given* a job with `0` valid SIRENs, *When* export is requested, *Then* the API returns HTTP `422` with a French explanation.

- **ID**: `SWE-EXP-001`
- **Parent SYS-ID(s)**: `SYS-FUNC-015`
- **Priority**: `SHOULD`
- **Statement**: The Export Preset Formatter on `GET /api/v1/jobs/{job_id}/export` shall accept an optional `preset` query parameter (`standard` default, `pennylane`, `tiime`, `sage_cegid`) for `csv` and `xlsx` exports, reshaping cleaned columns locally within `<= 2 s` for `10,000` rows using `;` delimiters (`UTF-8` for `pennylane`/`tiime`, `UTF-8-BOM` with `QUOTE_ALL` for `sage_cegid`), neutralizing spreadsheet-formula triggers, storing identifier columns as Excel text (`@`) to preserve leading zeros, and never transmitting data to any PA or third party (`v1.0-RD`).
- **Verification Method**: `Unit Test`
- **Acceptance Criteria (Given / When / Then)**:
  - *Given* a cleaned job, *When* `preset=sage_cegid` CSV is requested, *Then* the file is UTF-8 BOM, `;`-delimited with quoted fields and columns `Raison sociale`, `SIREN`, `SIRET`, `TVA intracommunautaire`, `Code postal`, `Ville`, and `Statut PA`.
  - *Given* a SIREN `012345678` or a name starting with `=`, *When* exported with any preset in CSV or XLSX, *Then* the leading zero is preserved (text format `@` in XLSX) and the formula trigger is neutralized.
  - *Given* an unknown `preset`, *When* requested, *Then* the API returns HTTP `400` with a French message.

- **ID**: `SWE-ANN-002`
- **Parent SYS-ID(s)**: `SYS-FUNC-007`
- **Priority**: `MUST`
- **Statement**: The Annuaire Result Importer shall parse the CSV/TXT result file downloaded from `facturation.chorus-pro.gouv.fr` and left-join the PA addressing status onto the cleaned dataset by 9-digit SIREN within `<= 2 s` for `10,000` rows (`v1.0-RD`).
- **Verification Method**: `Integration Test`
- **Acceptance Criteria (Given / When / Then)**:
  - *Given* a Chorus Pro result file containing `500` SIRENs, *When* imported, *Then* matching rows are updated with their PA routing status and unmatched rows remain `UNKNOWN_ANNUAIRE`.
  - *Given* a malformed file missing the SIREN column, *When* uploaded, *Then* the importer returns HTTP `400` with a French error message.

---

### 3.3 Module M3: Invoice PDF Compliance Auditor (`SWE-AUD-*`)

- **ID**: `SWE-AUD-001`
- **Parent SYS-ID(s)**: `SYS-FUNC-008`
- **Priority**: `MUST`
- **Statement**: The PDF Extractor shall inspect each uploaded PDF (`<= 10 MB`, `<= 20` pages) using PyMuPDF; if extracted text per page is `>= 50` characters, it shall send extracted text to the EU Gemini 2.5 Flash endpoint, otherwise it shall rasterize pages at `200 DPI` PNG and invoke the multimodal endpoint with a strict JSON schema within `<= 15 s` per document (`v1.0-RD`).
- **Verification Method**: `Integration Test`
- **Acceptance Criteria (Given / When / Then)**:
  - *Given* a native digital PDF invoice (`>= 50` chars/page), *When* audited, *Then* text is extracted locally without rasterization and parsed into the JSON schema.
  - *Given* a scanned image-only PDF (`< 50` chars/page), *When* audited, *Then* pages are rasterized at `200 DPI` PNG and sent to the EU LLM endpoint.

- **ID**: `SWE-AUD-002`
- **Parent SYS-ID(s)**: `SYS-FUNC-009`, `SYS-REG-001`, `SYS-REG-002`
- **Priority**: `MUST`
- **Statement**: The Deterministic CGI Rule Engine shall evaluate the extracted JSON against the 4 new Sept 1, 2027 mentions (Art. 242 nonies A CGI) and legacy French B2B mentions (Art. L441-9 C. com.), assigning `GREEN`, `AMBER`, or `RED` per criterion with French recommendations, and never assigning `RED` solely for the absence of *"Option pour le paiement de la TVA d'après les débits"* (assigning `AMBER` when services or mixed operations are detected) (`v1.0-RD`).
- **Verification Method**: `Unit Test`
- **Acceptance Criteria (Given / When / Then)**:
  - *Given* a service invoice missing the buyer's 9-digit SIREN, *When* evaluated, *Then* the buyer SIREN rule returns `RED`.
  - *Given* a service invoice without *"Option pour le paiement de la TVA d'après les débits"*, *When* evaluated, *Then* the rule returns `AMBER` (never `RED`) with a French verification prompt.

---

### 3.4 Module M4: Factur-X 1.10 Generator & Validator (`SWE-FTX-*`)

- **ID**: `SWE-FTX-001`
- **Parent SYS-ID(s)**: `SYS-FUNC-010`, `SYS-REG-003`
- **Priority**: `SHOULD`
- **Statement**: The Factur-X Generator shall produce a valid Factur-X 1.10 PDF/A-3 document embedding a UN/CEFACT CII XML (`EN 16931` profile) from structured invoice JSON in `<= 3 s` (`v1.0-RD`).
- **Verification Method**: `Integration Test`
- **Acceptance Criteria (Given / When / Then)**:
  - *Given* valid invoice JSON containing all 4 CGI mentions, *When* generated, *Then* the output is a PDF/A-3 file containing `factur-x.xml` passing XSD validation.
  - *Given* invoice JSON missing mandatory `EN 16931` fields, *When* submitted, *Then* the API returns HTTP `422` listing missing fields in French.

- **ID**: `SWE-FTX-002`
- **Parent SYS-ID(s)**: `SYS-FUNC-011`, `SYS-REG-003`
- **Priority**: `SHOULD`
- **Statement**: The Factur-X Validator shall execute a 3-stage pipeline (PDF/A-3 container check, CII XSD validation, and `saxonche` XSLT 2.0 Schematron validation for `EN 16931` + `BR-FR-CTC`) in `<= 2 s` and translate every failed assertion ID into plain French (`v1.0-RD`).
- **Verification Method**: `Unit Test`
- **Acceptance Criteria (Given / When / Then)**:
  - *Given* a Factur-X 1.10 file violating `BR-FR-CTC-01`, *When* validated, *Then* the validator returns `INVALID` with a plain-French explanation.
  - *Given* a plain PDF without embedded XML, *When* validated, *Then* stage 1 fails and returns `NO_EMBEDDED_XML` in French.

---

### 3.5 Module M5: Commercial Gating & Cabinet Workspaces (`SWE-WRK-*`)

- **ID**: `SWE-WRK-001`
- **Parent SYS-ID(s)**: `SYS-FUNC-012`, `SYS-FUNC-013`
- **Priority**: `MUST`
- **Statement**: The Commercial Gating Middleware shall allow unauthenticated and `FREE` sessions to auto-unlock and export CSV/Excel files with `<= 100` rows (`COMPLETED`, `is_unlocked = TRUE`), cap DINUM enrichment on `> 100`-row files to the first `100` rows (`PARTIAL_FREE`, `is_unlocked = FALSE`) with `1` free PDF audit (plus zero-exposure synthetic sample CSV and example PDF audit demos), and grant active `PME` workspaces (**Pass PME**, €49 excl. VAT through Oct 31, 2027) unlimited CSV/Excel unlocks + `10` PDF audits (`402` on 11th) while active `CABINET` workspaces receive unlimited CSV/Excel unlocks + unlimited white-label PDF audits (`v1.0-Launch`).
- **Verification Method**: `Integration Test`
- **Acceptance Criteria (Given / When / Then)**:
  - *Given* an unpaid anonymous session with a 100-row job, *When* processed, *Then* it transitions to `COMPLETED` with `is_unlocked = TRUE` and full export returns HTTP `200`.
  - *Given* an unpaid anonymous session with a 500-row job, *When* full CSV export is requested, *Then* the API returns HTTP `402 Payment Required`.
  - *Given* a valid Stripe `checkout.session.completed` webhook for a `PME_PASS` session with an optional `job_id`, *When* processed, *Then* `workspace.pass_tier` becomes `"PME"`, `job.is_unlocked` becomes `TRUE`, and DINUM enrichment is enqueued for rows `101+`.

- **ID**: `SWE-WRK-002`
- **Parent SYS-ID(s)**: `SYS-FUNC-014`
- **Priority**: `SHOULD`
- **Statement**: The Cabinet Workspace Service shall allow authenticated accounting-firm users with an active Cabinet Pack (valid through October 2027) to create isolated client workspaces and render white-labeled PDF audit reports containing the firm's uploaded logo and name (`v1.0-Launch`).
- **Verification Method**: `Integration Test`
- **Acceptance Criteria (Given / When / Then)**:
  - *Given* a Cabinet user with an uploaded PNG logo, *When* exporting a client PDF audit report, *Then* the PDF displays the cabinet's logo and name.
  - *Given* a Cabinet user without an active pass, *When* creating a client workspace, *Then* the API returns HTTP `403`.

---

## 4. Non-Functional, Security & GDPR Software Requirements

- **ID**: `SWE-NFR-001`
- **Parent SYS-ID(s)**: `SYS-NFR-001`, `SYS-REG-005`
- **Priority**: `MUST`
- **Statement**: All user-facing UI labels, validation errors, and PDF audit reports shall be authored in French (`fr-FR`) with zero raw XML/XPath exposed, and shall display the explicit non-PA *Solution Compatible* legal disclaimer (`v1.0-RD`).
- **Verification Method**: `Manual Inspection`
- **Acceptance Criteria (Given / When / Then)**:
  - *Given* any API `4xx`/`5xx` error or PDF report, *When* rendered, *Then* all text is in French and includes the non-PA disclaimer.

- **ID**: `SWE-NFR-002`
- **Parent SYS-ID(s)**: `SYS-NFR-002`
- **Priority**: `MUST`
- **Statement**: The Job Progress Stream shall emit Server-Sent Events (`text/event-stream`) every `<= 2 s` or `5%` progress increment with `processed_rows`, `total_rows`, and `status` (`v1.0-RD`).
- **Verification Method**: `Integration Test`
- **Acceptance Criteria (Given / When / Then)**:
  - *Given* a running 1,000-row CSV job, *When* subscribed to `/events`, *Then* the client receives progress updates at least every `2 s` until `PARTIAL_FREE` or `COMPLETED`.

- **ID**: `SWE-NFR-003`
- **Parent SYS-ID(s)**: `SYS-NFR-003`, `SYS-NFR-004`
- **Priority**: `MUST`
- **Statement**: All production compute, database, object storage, and LLM inference shall run exclusively in EU regions (`fr-par` / `europe-west9`), while local R&D (`v1.0-RD`) runs via Docker Compose on macOS at `€0` fixed monthly cost (`<= €15/mo` in early EU VPS staging) (`v1.0-RD`).
- **Verification Method**: `Manual Inspection`
- **Acceptance Criteria (Given / When / Then)**:
  - *Given* `docker-compose.yml` on macOS Apple Silicon, *When* started, *Then* Postgres 16 and MinIO run locally with zero cloud spend.

- **ID**: `SWE-NFR-004`
- **Parent SYS-ID(s)**: `SYS-NFR-005`
- **Priority**: `SHOULD`
- **Statement**: All interactive frontend views shall meet WCAG 2.1 Level AA / RGAA contrast (`>= 4.5:1`), keyboard navigation, and explicit ARIA labels (`v1.0-Launch`).
- **Verification Method**: `Manual Inspection`
- **Acceptance Criteria (Given / When / Then)**:
  - *Given* the upload and audit result pages, *When* audited with axe-core, *Then* zero critical or serious WCAG 2.1 AA violations are reported.

- **ID**: `SWE-SEC-001`
- **Parent SYS-ID(s)**: `SYS-REG-004`, `SYS-SEC-002`, `SYS-SEC-004`
- **Priority**: `MUST`
- **Statement**: The Ephemeral Purge Worker and S3 Lifecycle Policy shall permanently delete all uploaded files, parsed rows, and generated exports `<= 24 hours` after creation, and the API shall additionally support immediate 1-click user-initiated deletion (`DELETE /api/v1/jobs/{id}` returning HTTP `204` and purging S3 + DB records immediately); all data in transit and at rest shall be encrypted (TLS 1.2+ / AES-256) (`v1.0-RD`).
- **Verification Method**: `Integration Test`
- **Acceptance Criteria (Given / When / Then)**:
  - *Given* a job created `24h 01m` ago, *When* the hourly purge cron executes, *Then* both the S3 object and DB rows are permanently deleted.
  - *Given* an active job owned by the current tenant, *When* `DELETE /api/v1/jobs/{id}` is called, *Then* S3 objects and DB rows are deleted immediately and the endpoint returns HTTP `204`.

- **ID**: `SWE-SEC-002`
- **Parent SYS-ID(s)**: `SYS-SEC-001`
- **Priority**: `MUST`
- **Statement**: Every API endpoint accessing jobs, files, or reports shall enforce strict tenant isolation by `workspace_id` or HMAC-SHA256 signed `anon_session_token` cookie, returning HTTP `404` on cross-tenant access (`v1.0-RD`).
- **Verification Method**: `Security Audit`
- **Acceptance Criteria (Given / When / Then)**:
  - *Given* User A's `anon_session_token`, *When* requesting User B's `job_id`, *Then* the API returns HTTP `404`.

---

## 5. Edge-Case & Failure-Mode Matrix

| # | Scenario | Trigger / Input | Expected System Behavior | Linked `SWE-*` |
| :-: | :--- | :--- | :--- | :--- |
| 1 | **CP1252 / UTF-8-BOM** | French Excel CSV with `é/à/ç` | Auto-detect `UTF-8-BOM` or `CP1252`; decode cleanly without `UnicodeDecodeError`. | `SWE-CLN-001` |
| 2 | **Delimiter Variance** | `;` vs `,` vs `\t` | Sniff delimiter from first 20 lines; parse columns accurately. | `SWE-CLN-001` |
| 3 | **Leading-Zero Loss** | 8-digit SIREN `"55203253"` | Left-pad SIREN to 9 digits (`"055203253"`), SIRET to 14 digits. | `SWE-CLN-002` |
| 4 | **Scientific Notation** | `"7,32829E+13"` in SIRET | Parse `Decimal`, convert to 14-digit string, flag `APPROXIMATE_SIRET`; do NOT query DINUM by SIREN/SIRET directly — route to fuzzy matching (`SWE-CLN-005`) using company name + postal code with the surviving prefix as a tie-breaker. | `SWE-CLN-002`, `SWE-CLN-005` |
| 5 | **La Poste Exception** | SIRET with prefix `356000000` (La Poste SIREN) | Establishments: validate `sum(digits) % 5 == 0` instead of Luhn. Head office `35600000000048`: standard Luhn (digit sum 26 would fail mod-5). | `SWE-CLN-003` |
| 6 | **HTTP 429 ASN Spike** | 30 req/s ASN limit hit | Honor `Retry-After`, halve AIMD rate, retry up to 5 times. | `SWE-CLN-004` |
| 7 | **Closed Businesses** | `etat_administratif` ∈ `{"F","C"}` | Flag `CLOSED_ENTITY` in output; exclude from valid Annuaire export. | `SWE-CLN-004` |
| 8 | **Non-Diffusibles** | `statut_diffusion` ∈ `{"N","P"}`, `"[NON-DIFFUSIBLE]"` / `"[PROTÉGÉ]"` sentinels, or Luhn-valid SIREN with `results: []` | Preserve user-supplied name/address without overwriting; tag `"[NON-DIFFUSIBLE]"` or `NOT_FOUND_OR_NON_DIFFUSIBLE` (never `INVALID_SIREN`). | `SWE-CLN-004`, `SWE-CLN-006` |
| 9 | **Scanned / Skewed PDF** | `< 50` chars/page extracted | Rasterize at `200 DPI` PNG; route to EU Gemini 2.5 Flash. | `SWE-AUD-001` |
| 10 | **TVA sur les débits** | Missing on service invoice | Flag `AMBER` (never `RED`) with French verification prompt. | `SWE-AUD-002` |
| 11 | **Factur-X Schematron** | `BR-FR-CTC-*` failure | Return `INVALID` with plain-French explanation of the rule. | `SWE-FTX-002` |
| 12 | **Expired 24h Job** | Access after `created_at + 24h` | Return HTTP `410 Gone` (*"Ce fichier a expiré (purge RGPD 24h)."*). | `SWE-SEC-001` |

---

## 6. Bidirectional Requirements Traceability Matrix (RTM)

| `SYS-ID` (Doc 1) | Priority | Derived `SWE-ID(s)` (Doc 2) | Verification Method | Milestone |
| :--- | :--- | :--- | :--- | :--- |
| `SYS-FUNC-001` | `MUST` | `SWE-CLN-001` | Unit Test | `v1.0-RD` |
| `SYS-FUNC-002` | `MUST` | `SWE-CLN-002` | Unit Test | `v1.0-RD` |
| `SYS-FUNC-003` | `MUST` | `SWE-CLN-003` | Unit Test | `v1.0-RD` |
| `SYS-FUNC-004` | `MUST` | `SWE-CLN-004`, `SWE-CLN-006` | Unit + Integration Test | `v1.0-RD` |
| `SYS-FUNC-005` | `MUST` | `SWE-CLN-005` | Unit Test | `v1.0-RD` |
| `SYS-FUNC-006` | `MUST` | `SWE-ANN-001` | Unit Test | `v1.0-RD` |
| `SYS-FUNC-007` | `MUST` | `SWE-ANN-002` | Integration Test | `v1.0-RD` |
| `SYS-FUNC-008` | `MUST` | `SWE-AUD-001` | Integration Test | `v1.0-RD` |
| `SYS-FUNC-009` | `MUST` | `SWE-AUD-002` | Unit Test | `v1.0-RD` |
| `SYS-FUNC-010` | `SHOULD` | `SWE-FTX-001` | Integration Test | `v1.0-RD` |
| `SYS-FUNC-011` | `SHOULD` | `SWE-FTX-002` | Unit Test | `v1.0-RD` |
| `SYS-FUNC-012` | `MUST` | `SWE-WRK-001` | Integration Test | `v1.0-Launch` |
| `SYS-FUNC-013` | `MUST` | `SWE-WRK-001` | Integration Test | `v1.0-Launch` |
| `SYS-FUNC-014` | `SHOULD` | `SWE-WRK-002` | Integration Test | `v1.0-Launch` |
| `SYS-FUNC-015` | `SHOULD` | `SWE-EXP-001` | Unit Test | `v1.0-RD` |
| `SYS-REG-001` | `MUST` | `SWE-AUD-002` | Unit Test | `v1.0-RD` |
| `SYS-REG-002` | `MUST` | `SWE-AUD-002` | Unit Test | `v1.0-RD` |
| `SYS-REG-003` | `MUST` | `SWE-FTX-001`, `SWE-FTX-002` | Unit + Integration Test | `v1.0-RD` |
| `SYS-REG-004` | `MUST` | `SWE-SEC-001` | Integration Test | `v1.0-RD` |
| `SYS-REG-005` | `MUST` | `SWE-NFR-001` | Manual Inspection | `v1.0-RD` |
| `SYS-NFR-001` | `MUST` | `SWE-NFR-001` | Manual Inspection | `v1.0-RD` |
| `SYS-NFR-002` | `MUST` | `SWE-CLN-004`, `SWE-NFR-002` | Integration Test | `v1.0-RD` |
| `SYS-NFR-003` | `MUST` | `SWE-NFR-003` | Manual Inspection | `v1.0-RD` |
| `SYS-NFR-004` | `MUST` | `SWE-NFR-003` | Manual Inspection | `v1.0-RD` |
| `SYS-NFR-005` | `SHOULD` | `SWE-NFR-004` | Manual Inspection | `v1.0-Launch` |
| `SYS-SEC-001` | `MUST` | `SWE-SEC-002` | Security Audit | `v1.0-RD` |
| `SYS-SEC-002` | `MUST` | `SWE-SEC-001` | Integration Test | `v1.0-RD` |
| `SYS-SEC-003` | `MUST` | `SWE-CLN-006` | Unit Test | `v1.0-RD` |
| `SYS-SEC-004` | `MUST` | `SWE-SEC-001` | Integration Test | `v1.0-RD` |

**Audit Check:** 29/29 `SYS-*` IDs (100% of `MUST` and `SHOULD` requirements) from Doc 1 are covered. Zero gaps, zero orphan `SWE-*` IDs.
