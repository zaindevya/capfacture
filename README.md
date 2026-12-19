# Facture Pre-Flight

Upstream pre-flight readiness, client-data cleanup, and compliance audit SaaS for the **2026–2027 French e-invoicing reform** (*facturation électronique*).

> **Scope Boundary:** This product is an upstream *Solution Compatible* pre-flight tool. It is **not** a *Plateforme Agréée (PA)*, does **not** transmit invoices to the DGFiP/PPF or counterparty PAs, and does **not** perform e-reporting.

## Documentation

- [01-cahier-des-charges.md](docs/01-cahier-des-charges.md) — Cahier des Charges (French, `SYS-*`)
- [02-software-requirements.md](docs/02-software-requirements.md) — Software Requirements Specification (English, SMART `SWE-*` + RTM)
- [03-technical-conception.md](docs/03-technical-conception.md) — Technical Conception Document (English, C4, Mermaid, PostgreSQL DDL, OpenAPI, ADRs)

## Local Development (Phase 1)

```bash
# Start Postgres 16 + MinIO (local S3)
docker compose up -d
```
