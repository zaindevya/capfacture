# AGENTS.md — CapFacture Engineering & Testing Contract

## 1. Toolchain & Stack
- **Backend**: Python 3.12+ managed with `uv`, FastAPI, SQLAlchemy 2.0 (async), Alembic, `polars` + `fastexcel` (`calamine`), `procrastinate` (PostgreSQL 16 job queue), `httpx`, `pymupdf`, `weasyprint`, `factur-x`, `saxonche`.
- **Code Quality**: `ruff` (lint + format) and strict Python type hints on all functions/models.
- **Frontend**: Next.js App Router, strict TypeScript (`strict: true`), Tailwind CSS, shadcn/ui.

## 2. Source of Truth & Scope Boundary
- Always consult `docs/02-software-requirements.md` (`SWE-*`) and `docs/03-technical-conception.md` before implementing any module, schema, or endpoint.
- **Hard v1 Scope Boundary**: CapFacture is an upstream *Solution Compatible* pre-flight SaaS. Never implement Plateforme Agréée (PA) transmission, e-reporting, or AFNOR XP Z12-013 PA APIs.

## 3. Testing Contract
- **Unit Tests (`pytest`)**: Must run **100% offline** (zero live HTTP calls) using synthetic French fixtures in `backend/tests/fixtures/` covering all 12 Edge-Case Matrix scenarios in Doc 2 §5 (CP1252/BOM, delimiters, leading-zero loss, scientific notation `APPROXIMATE_SIRET` routing, La Poste mod-5 + head office `35600000000048`, HTTP 429 AIMD, closed establishments, non-diffusibles, scanned PDFs, *TVA sur les débits* `AMBER`, Factur-X Schematron, expired 24h `410 Gone`).
- **Integration Tests**: Run against local Docker Compose (PostgreSQL 16 + MinIO) with `respx` mocking DINUM (`recherche-entreprises.api.gouv.fr`) and Vertex AI EU endpoints.
- **Traceability**: Every test module or test function MUST reference its `SWE-*` ID in its docstring or pytest marker (e.g., `@pytest.mark.swe("SWE-CLN-003")`).

## 4. Non-Negotiable Guardrails
- **Zero PII in Logs**: Never log customer names, SIRENs, SIRETs, addresses, or file payloads. Log `job_id`, row counts, and timings only.
- **Strict Tenant Isolation**: Every DB query on `jobs`, `clean_rows`, `audit_reports`, and `client_folders` MUST filter by `workspace_id` or HMAC-signed `anon_session_token`, returning HTTP `404` on cross-tenant access.
- **French Localization (`fr-FR`)**: All user-facing UI strings, validation messages, PDF reports, and HTTP `4xx`/`5xx` `detail` payloads MUST be written in clear professional French.
- **DINUM & Chorus Pro**: Always send a descriptive `User-Agent` header to DINUM; cap unpaid anonymous/FREE jobs (`is_unlocked = FALSE`) with `> 100` rows to the first 100 DINUM rows (`PARTIAL_FREE`); cap Chorus Pro `.txt` exports to **both** `<= 5,000` SIRENs and `<= 900 KB` per file.
