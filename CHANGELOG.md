# Changelog

All notable changes to **TiersCheck** (`facture-preflight`) are documented in this file.

## [0.3.0] - 2026-12-22
### Added
- **Cabinet-first positioning & local accounting export presets** (`SWE-EXP-001` / `SYS-FUNC-015`): `standard`, `pennylane`, `tiime`, and `sage_cegid` CSV/XLSX export presets (strictly local formatting, formula neutralization, `@` text cells preserving leading zeros).
- **French SEO hub**: `sitemap.ts`, `robots.ts`, and 4 high-intent landing pages (`/nettoyer-fichier-clients-siren`, `/annuaire-ppf-chorus-pro`, `/audit-mentions-obligatoires-facture-2027`, `/validateur-factur-x-gratuit`).
- **3-tier flat-rate pricing & TiersCheck rebrand**: Gratuit TPE (`<= 100` rows), Pass PME (`49 € HT`), and Pack Cabinet (`299 € HT`).
- **Docs v0.3.0 synchronization**: Updated all 9 docs under `docs/` (including GDPR Art. 15–22 rights & ePrivacy cookie section, `50,000`-row cap, `29/29` `SYS-*` and `21/21` `SWE-*` traceability) and regenerated `docs/pdf/*.pdf`.

### Fixed
- Production Docker packaging copies `public/` static assets (`/samples/clients_exemple.csv`).
- Reused shared Procrastinate async connection pool and enforced `MAX_CSV_ROWS=50000` (`413` on overflow).

## [0.2.0] - 2026-12-19
### Added
- Flagship SaaS UI/UX upgrade: `Plus Jakarta Sans` + `JetBrains Mono` typography, custom SVG brand logo & favicon (`icon.svg`), frosted-glass sticky header with responsive mobile hamburger drawer, and 3-column B2B footer.
- Interactive before/after client-table preview (`HomePreview`) and 5-question FAQ accordion (`HomeFaq`) on `/`.
- SVG radial score ring on `AuditScorecard` (`/audit-facture/exemple` and live audits).
- Per-page `<title>` metadata across all routes.
- Operational, GDPR, QA, and roadmap documentation: `docs/04-deployment-runbook.md`, `docs/05-gdpr-compliance-pack.md`, `docs/06-qa-launch-checklist.md`, `docs/07-post-launch-roadmap.md`, and `CHANGELOG.md`.

### Fixed
- Mobile header 120px horizontal overflow at `390px` viewport.
- Blank screen on `/cabinet` when the backend API is unreachable (replaced with French error card + Retry/Login actions).
- `/factur-x` French currency formatting (`1 700,00 €`), adjacent error/success alert placement, consistent primary CTA styling, and `id`/`htmlFor` associations on all 19 form fields.
- Aligned backend `max_upload_bytes` (`25 MB` / `26214400` bytes) with `SWE-CLN-001` and frontend dropzone limits.

## [0.1.1] - 2026-12-19
### Added
- 1-click immediate GDPR deletion (`DELETE /api/v1/jobs/{id}`) with `PurgeJobButton`.
- Zero-exposure demo testing: synthetic sample CSV (`/samples/clients_exemple.csv`) and `/audit-facture/exemple`.

## [0.1.0] - 2026-12-19
### Added
- Production & compliance hardening: establishment-level SIRET checks (`ESTABLISHMENT_CLOSED`, `ESTABLISHMENT_NOT_FOUND`), `SIREN_SIRET_MISMATCH`, `AMBIGUOUS_MATCH`, `TVA_SIREN_MISMATCH`, in-memory rate limiting, Stripe webhook hardening, and `recover_stale_jobs` worker heartbeat.

## [0.1.0-rc1] - 2026-12-19
### Added
- Full M1–M5 implementation (CSV/Excel cleaner, DINUM AIMD worker, Chorus Pro Annuaire bridge, Vertex AI EU PDF auditor, Factur-X 1.10 generator/validator, Stripe billing, Cabinet workspaces, French legal pages, and `docker-compose.prod.yml`).

## [0.0.1] - 2026-12-19
### Added
- Initial frozen specifications (`docs/00`–`03`) and engineering contract (`AGENTS.md`).
