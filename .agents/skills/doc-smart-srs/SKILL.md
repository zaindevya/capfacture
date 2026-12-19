---
name: doc-smart-srs
description: Drafts or updates Doc 2 (Software Requirements Specification / SRS) in English, deriving atomic, testable SMART software requirements (SWE-*) from Doc 1 System Requirements (SYS-*) with acceptance criteria, edge-case matrices, and a bidirectional traceability matrix. Use ONLY when authoring, auditing, or updating Doc 2 (SRS). Do NOT use for the French Cahier des Charges (Doc 1), low-level architecture/schemas (Doc 3), or implementation code.
---

# Doc 2 Skill: Software Requirements Specification (SMART Standard)

## Prerequisites
1. Load `fr-einvoice-domain`.
2. Read the completed **Doc 1 (`Cahier des Charges`)** in the repository first. Never invent orphan system requirements—every `SWE-*` MUST trace back to one or more `SYS-*` IDs from Doc 1.

## Output Language & Standard
- Written in crisp engineering **English** (preserving exact French legal terms and UI copy strings in quotes/italics where required, e.g., *"TVA sur les débits"*, *"[NON-DIFFUSIBLE]"*).
- Follows **ISO/IEC/IEEE 29148** structure combined with strict **SMART** criteria.

## Mandatory SMART Rule for Every `SWE-*` Requirement
Reject vague words (*"fast", "user-friendly", "accurate", "robust", "handle properly"*). Every requirement card MUST satisfy all 5 dimensions:
- **S (Specific)**: Unambiguous actor/subsystem, trigger, and exact behavior ("The CSV Ingestion Engine shall...").
- **M (Measurable)**: Quantifiable threshold, format, HTTP status, regex/checksum rule, or exact tolerance (e.g., `<= 300 ms p95`, `900 KB max chunk`, `Luhn + La Poste modulo-5 rule`, `>= 95% field extraction F1 on digital PDFs`).
- **A (Achievable)**: Feasible within solo-builder v1 constraints (DINUM 7 req/s IP & 30 req/s ASN limits, EU-hosted services, near-€0 R&D stack).
- **R (Relevant)**: Explicitly linked via `Parent: SYS-xxx-NNN`.
- **T (Time-bound / Bounded Execution)**: Explicit latency budget, timeout, retry ceiling, TTL (e.g., 24h auto-purge, 30-day cache TTL), or release milestone (`v1.0-RD` / `v1.0-Launch`).

## Standard Requirement Format
Use this exact compact schema for each requirement:

- **ID**: `SWE-<MODULE>-<NNN>` (Modules: `CLN`, `ANN`, `AUD`, `FTX`, `WRK`, `SEC`, `NFR`)
- **Parent SYS-ID(s)**: `SYS-...`
- **Priority**: `MUST` | `SHOULD` | `COULD`
- **Statement**: Formal "shall" statement meeting SMART criteria.
- **Verification Method**: `Unit Test` | `Integration Test` | `Load Test` | `Security Audit` | `Manual Inspection`
- **Acceptance Criteria (Given / When / Then)**: At least 1 happy path + 1 failure/edge case.

## Mandatory Document Sections
1. **Introduction & Traceability Convention**
2. **External Interface Requirements** (DINUM API contract/limits, Chorus Pro `.txt`/CSV bridge formats, LLM EU endpoint contract, Stripe webhook interface, Browser/SSE interface)
3. **Functional Software Requirements by Module** (`SWE-CLN-*`, `SWE-ANN-*`, `SWE-AUD-*`, `SWE-FTX-*`, `SWE-WRK-*`)
4. **Non-Functional, Security & GDPR Software Requirements** (`SWE-NFR-*`, `SWE-SEC-*`)
5. **Edge-Case & Failure-Mode Matrix** (CP1252/BOM encodings, Excel scientific-notation SIRETs, La Poste SIRET, HTTP 429 ASN spikes, non-diffusible records, scanned/skewed PDFs, invalid Factur-X XSLT/Schematron rules, expired 24h jobs)
6. **Bidirectional Requirements Traceability Matrix (RTM)**
   - Table mapping `SYS-ID -> SWE-ID(s) -> Verification Method -> Milestone`.
   - Audit check: **100% of `MUST` and `SHOULD` `SYS-*` IDs from Doc 1 must be covered** (flag any uncovered ID explicitly).

## Constraints
- Keep requirements decoupled from low-level implementation internals (no SQL `CREATE TABLE` statements or Python package imports—those belong in Doc 3).
