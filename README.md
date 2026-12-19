# Facture Pre-Flight (CapFacture)

Upstream pre-flight readiness, client-data hygiene, and compliance audit SaaS for the **2026–2027 French e-invoicing reform** (*facturation électronique*).

> **Scope Boundary:** This product is an upstream *Solution Compatible* pre-flight tool. It is **not** a *Plateforme Agréée (PA)*, does **not** transmit invoices to the DGFiP/PPF or counterparty PAs, and does **not** perform e-reporting.

## Documentation

- [00-project-overview-en.md](docs/00-project-overview-en.md) — Executive Project Overview (English) · [PDF (v0.2.0)](docs/pdf/00-project-overview-en.pdf)
- [00-project-overview-fr.md](docs/00-project-overview-fr.md) — Présentation du Projet (Français) · [PDF (v0.2.0)](docs/pdf/00-project-overview-fr.pdf)
- [01-cahier-des-charges.md](docs/01-cahier-des-charges.md) — Cahier des Charges (French, `SYS-*`) · [PDF (v0.2.0)](docs/pdf/01-cahier-des-charges.pdf)
- [02-software-requirements.md](docs/02-software-requirements.md) — Software Requirements Specification (English, SMART `SWE-*` + RTM) · [PDF (v0.2.0)](docs/pdf/02-software-requirements.pdf)
- [03-technical-conception.md](docs/03-technical-conception.md) — Technical Conception Document (English, C4, Mermaid, PostgreSQL DDL, OpenAPI, ADRs) · [PDF (v0.2.0)](docs/pdf/03-technical-conception.pdf)
- [04-deployment-runbook.md](docs/04-deployment-runbook.md) — Production Deployment & Operations Runbook · [PDF (v0.2.0)](docs/pdf/04-deployment-runbook.pdf)
- [05-gdpr-compliance-pack.md](docs/05-gdpr-compliance-pack.md) — Dossier de Conformité RGPD & Pré-Lancement Légal (Français) · [PDF (v0.2.0)](docs/pdf/05-gdpr-compliance-pack.pdf)
- [06-qa-launch-checklist.md](docs/06-qa-launch-checklist.md) — Pre-Launch QA & Compliance Checklist · [PDF (v0.2.0)](docs/pdf/06-qa-launch-checklist.pdf)
- [07-post-launch-roadmap.md](docs/07-post-launch-roadmap.md) — Post-Launch Roadmap (Phase 2 & 2027+) · [PDF (v0.2.0)](docs/pdf/07-post-launch-roadmap.pdf)
- [CHANGELOG.md](CHANGELOG.md) — Release History

To regenerate all validation PDFs:

```bash
python3 scripts/build_docs_pdf.py
```

## Local Development

```bash
# Start Postgres 16 + MinIO (local S3) + Mailpit (http://localhost:8025)
docker compose up -d
```

```bash
# Backend API (Python 3.12+, uv)
cd backend
uv sync
uv run alembic upgrade head
uv run python -m app.worker.ensure_schema
uv run uvicorn app.main:app --reload

# Background worker (in a second terminal)
uv run python -m procrastinate --app=app.worker.app.procrastinate_app worker --concurrency 4

# Quality gates
uv run ruff check . && uv run ruff format --check .
uv run pytest   # integration test requires docker compose (PostgreSQL + MinIO)

# Frontend
cd ../frontend && npm install && npm run dev
```

## Security & Data Protection

- Anonymous sessions use HMAC-SHA256 signed, HttpOnly, SameSite=Lax cookies; every query is tenant-scoped (cross-tenant access returns `404`).
- Uploaded files are purged after 24 h (RGPD) or immediately via 1-click user deletion (`DELETE /api/v1/jobs/{id}`); logs contain job identifiers and counters only — never client data.
- CSV/XLSX exports neutralise spreadsheet formulas; uploads are capped (`MAX_UPLOAD_BYTES`, default 25 Mo).
- With `APP_ENV=production`, the API refuses to start without a strong `ANON_SESSION_SECRET`, `JWT_SECRET`, `COOKIE_SECURE=true`, and EU-resident Vertex AI / S3 / Stripe configuration.
