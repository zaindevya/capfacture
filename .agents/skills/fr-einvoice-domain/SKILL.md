---
name: fr-einvoice-domain
description: Authoritative regulatory, normative, and product-scope reference for the French e-invoicing reform (2026-2027), AFNOR XP Z12-012/013/014, Factur-X 1.10, DINUM Sirene API constraints, and GDPR boundaries. Use whenever drafting specifications, compliance rules, legal mentions, or architecture for this SaaS. Do NOT use for generic frontend styling, CI/CD, or unrelated refactoring.
---

# French E-Invoicing Pre-Flight Domain Guardrail

## 1. Mandatory Terminology (As of Dec 2026)
Always enforce current DGFiP / AFNOR terminology across French and English documents:
- **Plateforme Agréée (PA)**: Tax-authority-registered platform (3-year renewable registration by DGFiP; formerly *PDP*). Only a PA can transmit/receive e-invoices and push tax data to the administration.
- **Solution Compatible**: Unregistered software/tool (formerly *Opérateur de Dématérialisation / OD*) that prepares or enriches data upstream/downstream of a PA.
- **Portail Public de Facturation (PPF)**: State-run central **Annuaire** (directory of electronic invoicing addresses) and tax data concentrator—no longer an invoice exchange portal since October 2024.

## 2. Hard Product Scope Boundary (Non-Negotiable)
- This product is an **upstream pre-flight readiness, client-data cleanup, and compliance audit SaaS**.
- It is **NOT** a Plateforme Agréée (PA), does **NOT** transmit invoices to DGFiP/PPF or counterparty PAs, does **NOT** perform e-reporting, and does **NOT** require DGFiP registration, ISO 27001, or SecNumCloud certification.
- Every document must state this boundary explicitly to prevent scope creep and legal misrepresentation.

## 3. Regulatory Timeline & Financial Risk
- **Sept 1, 2026 (Already in force)**: Mandatory **reception** of e-invoices for all VAT-liable French businesses; mandatory **emission** + e-reporting for Grandes Entreprises (GE) and ETI.
- **Sept 1, 2027 (Target deadline)**: Mandatory **emission** + e-reporting for PMEs, TPEs, and micro-entreprises.
- **Sanctions (Loi de finances pour 2026)**: Emitting an invoice outside the mandatory electronic circuit exposes the issuer to a **€50 fine per invoice**, capped at **€15,000 per calendar year**.

## 4. Normative & Compliance Baseline
- **4 New Mandatory Invoice Mentions (Art. 242 nonies A CGI / Décret 2022-1299)**:
  1. Buyer's 9-digit **SIREN**.
  2. **Delivery address** of goods (if different from billing address).
  3. **Nature/category of the operation**: *livraison de biens*, *prestation de services*, or *opérations mixtes*.
  4. **Option pour le paiement de la TVA d'après les débits** (only when elected by the seller—never flag red solely for absence; flag amber for user verification when services/mixed are detected).
- **AFNOR Standards**:
  - **XP Z12-012 v1.5** (published Dec 10, 2026): Core formats (Factur-X, UBL, CII), profiles (`EN 16931` and `EXTENDED-CTC-FR`), French business rules (`BR-FR-CTC`), and mandatory lifecycle statuses (*déposée, rejetée, refusée, encaissée*).
  - **XP Z12-013**: APIs between enterprise IS and PAs (reference only; out of scope for direct PA routing in v1).
  - **XP Z12-014 v1.5** (published Dec 10, 2026): 44 B2B use cases (deposits, self-billing, factoring, recipient without PA, etc.).
- **Factur-X**: Align with **Factur-X 1.10 / ZUGFeRD 2.6** (published Dec 8, 2026; PDF/A-3 + embedded UN/CEFACT CII XML). Target profile `EN 16931` (note: `BASIC WL` is only tolerated in France until Sept 1, 2027).

## 5. External Data & Privacy Constraints
- **DINUM API Recherche d'Entreprises** (`https://recherche-entreprises.api.gouv.fr`): Free, unauthenticated, strictly rate-limited to **7 req/s per IP** and **30 req/s per ASN**. Must send a descriptive `User-Agent` header (e.g., `CapFacture-Preflight/0.1 (contact@capfacture.fr)`) and handle HTTP `429 Retry-After`. Fully non-diffusible businesses (`statut_diffusion = "N"`) are omitted from search responses (`results: []`), while partially diffusible/protected records return `statut_diffusion = "P"` or field sentinels `"[NON-DIFFUSIBLE]"` / `"[PROTÉGÉ]"`. Preserve user data without overwriting on any sentinel or `statut_diffusion` ∈ `{"N", "P"}`, and tag a Luhn-valid SIREN returning `results: []` as `NOT_FOUND_OR_NON_DIFFUSIBLE` (not `INVALID_SIREN`).
- **PPF Annuaire Batch Bridge**: Programmatic API access is restricted to accredited PAs. v1 uses file-based export of verified 9-digit SIREN `.txt` chunks (**both `<= 5,000 SIRENs per file` and `<= 900 KB`**, strictly under the 1 MB Chorus Pro ceiling) for manual upload on `facturation.chorus-pro.gouv.fr` and re-import of the result file.
- **GDPR / Hosting**: EU-only hosting (France preferred), ephemeral uploaded client/invoice file retention (**auto-purge at 24 hours**), zero LLM training on customer payloads.

## 6. Builder & Commercial Constraints
- Dec 2026 – May 2027: Personal R&D only, near-€0 fixed infra cost, zero revenue/commercial launch.
- June 2027: Commercial launch (T-90 days), self-serve SME one-time unlock (€79–€149) + B2B2B *Cabinet d'expertise comptable* seasonal pass (€299–€499) with white-labeled PDF audit reports.
