# Changelog

All notable changes to **CapFacture** (`facture-preflight`) are documented in this file.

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
