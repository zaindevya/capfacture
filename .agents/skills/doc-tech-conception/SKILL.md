---
name: doc-tech-conception
description: Drafts or updates Doc 3 (Technical Conception / Architecture Design Document) in English, translating Doc 2 SMART software requirements (SWE-*) into C4 architecture, Mermaid sequence diagrams, PostgreSQL DDL, OpenAPI contracts, rate-limiter/worker mechanics, security design, and ADRs. Use ONLY when authoring, reviewing, or updating Doc 3 (Technical Conception). Do NOT use for Doc 1 (Cahier des Charges), Doc 2 (SRS), or writing source code files.
---

# Doc 3 Skill: Technical Conception Document (TCD)

## Prerequisites
1. Load `fr-einvoice-domain`.
2. Read **Doc 2 (`SRS`)** in the repository first. Every architectural component, database table, API endpoint, and background job MUST trace back to `SWE-*` IDs.

## Output Language & Engineering Rigor
- Written in concise, senior-level **English** (targeted at an experienced systems/embedded engineer moving into Python/Next.js cloud SaaS).
- **Zero hand-waving**: Provide exact schemas, HTTP endpoints, state transitions, error payloads, and algorithmic formulas—not marketing prose.
- **Diagrams**: Use **Mermaid** (`flowchart`, `sequenceDiagram`, `erDiagram`, `stateDiagram-v2`). Avoid ASCII-art box diagrams.

## Mandatory Document Sections
1. **Architecture Overview & C4 Views**
   - System Context diagram (Users, SaaS, DINUM API, Chorus Pro manual bridge, Vertex AI EU, Stripe, Scaleway S3).
   - Container diagram (Next.js frontend, FastAPI API, Procrastinate worker, PostgreSQL 16, Scaleway Object Storage `fr-par`).
2. **Architecture Decision Records (ADRs)**
   - Structured table/cards (Context, Decision, Alternatives Rejected, Consequences) covering:
     - `ADR-001`: Python/FastAPI + `uv` vs. Rust/Node backend (Factur-X / `saxonche` / `weasyprint` ecosystem).
     - `ADR-002`: Procrastinate on PostgreSQL vs. Redis/Celery (zero extra infra).
     - `ADR-003`: Hybrid LLM extraction + deterministic CGI rule engine vs. pure LLM auditing.
     - `ADR-004`: `saxonche` (XSLT 2.0) vs. JVM sidecar / `lxml` for EN 16931 + `BR-FR-CTC` Schematron validation.
     - `ADR-005`: 30-day shared Postgres `sirene_cache` + Phase 2 local DuckDB/INSEE Parquet escape hatch.
     - `ADR-006`: Dual-layer 24h GDPR purge (worker cron + S3 bucket lifecycle rule).
3. **Detailed Component Design (Per Module)**
   - **M1 CSV Cleaner & DINUM Engine**: Encoding/delimiter pipeline, Luhn + La Poste + TVA intra formulas, AIMD token-bucket state machine for 7 req/s IP & 30 req/s ASN limits, fuzzy match scoring formula, non-diffusible preservation rule.
   - **M2 PPF Annuaire Batch Bridge**: 900 KB chunking algorithm, Chorus Pro result parser/joiner.
   - **M3 PDF Compliance Auditor**: PyMuPDF text-vs-raster decision threshold, Gemini 2.5 Flash Pydantic JSON schema, deterministic rule evaluation table.
   - **M4 Factur-X 1.10 Engine**: WeasyPrint + CII XML + PDF/A-3 packaging (`factur-x`), 3-stage validator (Container -> XSD -> `saxonche` Schematron -> French error translator).
4. **Physical Data Model & Retention Architecture**
   - Mermaid ERD + complete PostgreSQL 16 DDL with indexes, constraints, multi-tenant isolation (`workspace_id` / `anon_session_token`), and 24h TTL cascade.
5. **API & Event Contracts**
   - REST endpoints table (method, path, auth/session mode, request/response JSON schemas, HTTP status codes) + SSE event payload contract for live job progress.
6. **Security, GDPR & Threat Model**
   - Ephemeral file handling, signed anonymous session cookies, magic-link auth, cabinet tenant isolation, LLM prompt-injection & PII minimization controls, zero-training EU endpoint configuration.
7. **Deployment Topology, Observability & FinOps**
   - Local Docker Compose (€0 R&D on macOS Apple Silicon) vs. June 2027 EU production VPS topology (€6–€15/mo), structured JSON logging, health checks, and cost-per-job breakdown.
8. **SWE-to-Architecture Traceability Matrix**
   - Maps every `SWE-*` ID from Doc 2 to its owning module, DB table(s), API endpoint(s), and automated test layer.

## Quality Gates
- Every `SWE-*` ID in Doc 2 appears in Section 8.
- No component violates the non-PA scope boundary from `fr-einvoice-domain`.
- Local R&D stack runs cleanly on macOS M4 with €0 fixed monthly cost.
