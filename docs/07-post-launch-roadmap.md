# Post-Launch Roadmap (Phase 2 & 2027+) — TiersCheck

**Version:** 1.1  
**Date:** December 22, 2026  

> [!IMPORTANT]
> **Scope Boundary Preserved:** All Phase 2 evolutions remain strictly within TiersCheck's *Solution Compatible* upstream preparation scope (no PA accreditation, no DGFiP/PPF invoice transmission, no e-reporting).

---

## Q1 2027 — Normative & Pilot Readiness
- **FNFE-MPE Schematron `v1.5`**: Upgrade bundled XSLT 2.0 Schematron rules to align with AFNOR `XP Z12-012 v1.5`.
- **Cabinet Pilot Program**: Run closed UAT with 3–5 partner *cabinets d'expertise comptable* on anonymized client portfolios, including real import validation of the v1 local export presets (`Pennylane`, `Tiime`, `Sage / Cegid`) against each vendor's official template.

## Q2 2027 — Commercial Launch (June 2027, T-90 Days)
- **Public Launch**: Open Stripe live payments (€49 excl. VAT Pass PME / €299 excl. VAT Cabinet Pack).
- **DINUM Telemetry**: Monitor `sirene_cache` hit ratio and HTTP `429` frequency under real traffic.

## Phase 2 (Post-Launch Scale)
- **Local DuckDB + INSEE SIRENE Parquet Mirror (`ADR-005`)**: If DINUM ASN rate limits tighten during the July–August 2027 rush, query a local monthly INSEE SIRENE Parquet snapshot via DuckDB for instant zero-rate-limit lookups.
- **Multi-Seat Cabinet Teams**: Allow multiple *collaborateurs* under a single Cabinet workspace with folder search and filtering.
- **Expanded Accounting Export Presets**: Add column-mapped local CSV/XLSX presets for additional French accounting tools (e.g., ACD, Quadratus, EBP, Silae) beyond the v1 `Pennylane`, `Tiime`, and `Sage / Cegid` presets.
- **Batch PDF Template Auditing**: Upload a ZIP of multiple invoice templates in one Cabinet job.
