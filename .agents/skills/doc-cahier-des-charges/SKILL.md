---
name: doc-cahier-des-charges
description: Drafts or updates Doc 1 (Cahier des Charges) in idiomatic French, capturing market trends, 2026-2027 legal mandates, user personas (TPE/PME and cabinets d'expertise comptable), functional/non-functional expectations, and uniquely numbered System Requirements (SYS-*). Use ONLY when creating, reviewing, or updating Doc 1 (Cahier des Charges). Do NOT use for SMART software specs (Doc 2), technical design (Doc 3), or writing application code.
---

# Doc 1 Skill: Cahier des Charges (French)

## Prerequisites
Always load and obey `fr-einvoice-domain` before writing or editing Doc 1.

## Output Language & Tone
- **100% crisp, idiomatic professional French** (no Franglais unless standard technical acronyms like CSV, PDF/A-3, API, SaaS, RGPD, Factur-X).
- Written as an executive-ready product & systems specification suitable for both technical review and external stakeholders (partners, *experts-comptables*, legal advisors).

## Mandatory Document Structure
1. **Métadonnées & Historique des versions** (version, date, statut, auteur, périmètre).
2. **Contexte Réglementaire, Tendances Marché & Enjeux (2026–2027)**
   - Current state (post-1er sept. 2026 reception wave), upcoming 1er sept. 2027 SME/TPE cliff, €50/invoice sanction, friction points seen by SMEs and accounting firms (dirty CRMs, Excel SIREN corruptions, legacy Word/Excel invoice templates, PA onboarding bottlenecks).
3. **Positionnement Produit & Limites de Périmètre (In-Scope / Out-of-Scope)**
   - Explicit comparison table distinguishing this pre-flight SaaS from a **Plateforme Agréée (PA)** and from the **PPF**.
4. **Cibles Utilisateurs, Personas & Parcours Clés**
   - Persona A: Dirigeant / Responsable administratif TPE-PME (self-serve "Trojan Horse" flow: 15 free rows / 1 free PDF -> paid unlock).
   - Persona B: Collaborateur / Associé en *cabinet d'expertise comptable* (multi-dossier batch cleaning, Chorus Pro *Annuaire* bridge, white-labeled client PDF reports).
5. **Exigences Système (System Requirements)**
   Every requirement MUST have a unique, immutable ID, MoSCoW priority (`MUST`, `SHOULD`, `COULD`, `WON'T`), target persona, and clear customer-value rationale:
   - `SYS-FUNC-001`..`N`: Functional modules (M1 CSV/Excel Cleaner, M2 PPF Annuaire Batch Bridge, M3 Sample Invoice PDF Auditor, M4 Factur-X Generator & Validator, M5 Commercial Gating & Cabinet Workspaces).
   - `SYS-REG-001`..`N`: Regulatory, legal mention, AFNOR, and RGPD/24h purge requirements.
   - `SYS-NFR-001`..`N`: Performance perception, UX/French localization, availability, EU residency, accessibility, and cost-efficiency constraints.
   - `SYS-SEC-001`..`N`: Data isolation (multi-tenant cabinets), ephemeral storage, encryption in transit/at rest, non-diffusible data respect.
6. **Critères d'Acceptation Métier & Indicateurs de Succès (KPIs)**
7. **Risques Projet, Contraintes Calendaires & Hypothèses** (R&D phase Dec 2026–May 2027 vs. Launch June 2027).

## Quality Gates (Verify Before Finishing)
- Every `SYS-*` ID is unique, atomic (one need per ID), and implementation-agnostic (describes **WHAT** the customer/law requires, never Python libraries or Postgres tables).
- Explicit "Hors périmètre (v1)" section lists PA accreditation, tax transmission, e-reporting, and ERP real-time sync.
- All French regulatory terms match `fr-einvoice-domain`.
