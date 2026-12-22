# CapFacture — Project Overview

## 1. Executive Summary

**CapFacture** is an upstream readiness, client-data hygiene, and pre-emission compliance audit platform built for France's mandatory 2026–2027 electronic invoicing reform (*facturation électronique*).

Before a French business can successfully emit electronic invoices through an accredited platform, two prerequisites must be met: its **client directory** (company names, SIREN/SIRET identifiers, VAT numbers, and addresses) must be accurate, and its **invoice templates** must include all legally required mentions. In practice, most small and medium-sized businesses operate with corrupted spreadsheet exports and outdated Word or Excel invoice layouts.

CapFacture bridges this gap ahead of the legal deadline. It enables business owners and accounting firms to clean and verify client lists against official French public records, prepare national directory checks, and audit invoice templates against the 2027 legal requirements—eliminating invoice rejections and regulatory penalties before live emission begins.

---

## 2. Regulatory Context & Market Need

### Mandatory Reform Timeline
- **September 1, 2026 (in force):** All VAT-liable businesses in France are required to **receive** electronic invoices. Large enterprises (GE) and mid-sized companies (ETI) are also required to **issue** electronic invoices and perform e-reporting.
- **September 1, 2027 (target deadline):** All small and medium-sized businesses (PME), very small businesses (TPE), and micro-enterprises must **issue** compliant electronic invoices and perform e-reporting.

### Operational & Financial Exposure
1. **Direct Tax Penalties:** Under the 2026 Finance Act, issuing an invoice outside the mandatory electronic circuit exposes the issuer to a **€50 fine per invoice**, capped at **€15,000 per calendar year**.
2. **Invoice Rejections & Cash-Flow Delays:** Any invoice containing an invalid client identifier, a closed establishment, or a missing legal mention is rejected by the recipient's accredited platform, delaying payment collection.
3. **Corrupted Client Directories:** Legacy CRM and spreadsheet exports routinely introduce silent data errors—missing SIREN/SIRET numbers, dissolved entities, stripped leading zeros, and Excel scientific notation (e.g., `7,32829E+13`).
4. **Non-Compliant Invoice Templates:** Invoices still produced in Word, Excel, or legacy billing tools frequently omit the **four new mandatory legal mentions** introduced for the 2027 mandate, alongside existing French B2B requirements.

---

## 3. Product Positioning & Scope

> [!IMPORTANT]
> **Scope Boundary:** CapFacture is an upstream **Solution Compatible** dedicated to pre-emission preparation and compliance auditing. It is **not** a *Plateforme Agréée (PA)*, does **not** transmit live invoices to the French tax authority (DGFiP/PPF) or counterparty platforms, and does **not** perform e-reporting.

| Dimension | CapFacture (v1) | Plateforme Agréée (PA) | Portail Public de Facturation (PPF) |
| :--- | :--- | :--- | :--- |
| **Regulatory Status** | *Solution Compatible* (pre-emission) | DGFiP-accredited platform | State public infrastructure |
| **Primary Role** | Client-data cleanup, PDF audit, Factur-X generation & validation | Live invoice emission, reception, fiscal controls, lifecycle routing | Central addressing directory & tax data concentrator |
| **Live Invoice Transmission** | **No** (local export only) | **Yes** (inter-PA & PPF routing) | **No** (directory & tax hub only) |
| **Usage Window** | Pre-onboarding preparation (T-90 days to T0) & spot checks | Continuous daily operations | Continuous operations |

---

## 4. Core Capabilities

1. **Client Directory Hygiene:**
   Ingests CSV and Excel client files, automatically repairs spreadsheet formatting errors (scientific notation, stripped leading zeros, stray characters), validates French company identifiers (SIREN/SIRET) and VAT keys, verifies active status against official French public records, flags closed businesses, computes missing French VAT numbers offline, and recovers missing identifiers via company name and postal code matching.
2. **National Directory Readiness Bridge (Chorus Pro):**
   Packages verified, deduplicated 9-digit SIRENs into compliant `.txt` batches for manual upload to the national *Annuaire PPF* on Chorus Pro, and merges the returned addressing statuses back into the client spreadsheet.
3. **Invoice Template Compliance Audit:**
   Extracts structured data from any sample PDF invoice (native or scanned) and evaluates it against both the **four new 2027 mandatory mentions** and classic French B2B invoicing rules, delivering a clear **Green / Amber / Red** scorecard with actionable remediation guidance in French.
4. **Factur-X Generation & Verification:**
   Generates a compliant sample Factur-X 1.10 electronic invoice or validates an existing Factur-X file, translating technical validation errors into clear, non-technical French.

---

## 5. Target Users & Operating Model

### Small & Medium-Sized Businesses (TPE / PME)
*1 to 50 employees, currently invoicing with Word, Excel, or legacy software.*
- **Frictionless Entry:** Upload a client spreadsheet or sample PDF invoice with no account creation required, or test immediately with zero data exposure using the built-in synthetic sample file, interactive preview, and example PDF audit.
- **Free TPE Tier (up to 100 clients):** Full local checks, full DINUM/SIRENE enrichment, CSV/Excel export, and Chorus Pro `.txt` batches for files up to **100 client rows**, plus **1 complete PDF invoice audit** and Factur-X 1.10 tools — no account required.
- **Pass PME (€49 excl. VAT, one-time through Oct 31, 2027):** Unlimited client files (up to 25 MB, re-uploads included), unlimited Chorus Pro Annuaire exports, and **10 PDF invoice audits** for one company (no recurring subscription).

### Accounting Firms (*Cabinets d'Expertise Comptable*)
*Managing 30 to 300 SME/TPE client portfolios ahead of September 2027.*
- **Cabinet Pack:** Subscribe once (**€299 excl. VAT**, valid through October 31, 2027) to manage isolated folders for each client.
- **Industrialized Preparation:** Clean client directories in bulk, prepare national directory checks, and audit client invoice templates across the entire portfolio.
- **White-Label Reporting:** Export professional PDF audit reports branded with the accounting firm's own logo and contact details for direct delivery to clients.

---

## 6. Data Protection & Sovereignty Commitments

- **European Hosting:** All application infrastructure, temporary storage, and AI processing remain strictly within the European Union (France).
- **Automatic 24-Hour Purge & 1-Click Deletion:** Every uploaded client file and PDF invoice is automatically and permanently deleted within **24 hours**, and users can trigger **immediate 1-click deletion** at any time.
- **Zero AI Training:** Customer data and invoice payloads are never used to train AI models.

---

## 7. Delivery Roadmap

- **December 2026 – May 2027:** R&D and validation phase on synthetic datasets.
- **June 2027 (T-90 Days):** Commercial launch—90 days ahead of the September 1, 2027 mandatory emission deadline for TPE/PMEs.
