# Pre-Launch QA & Compliance Checklist — CapFacture

**Target Launch:** June 2027 (T-90 days before Sept 1, 2027 SME/TPE e-invoicing mandate)

---

## 1. Automated Quality Gates
- [ ] `cd backend && uv run ruff check . && uv run ruff format --check .` passes with zero warnings.
- [ ] `cd backend && uv run pytest` passes 100% (offline unit tests + Docker Compose Postgres/MinIO integration tests).
- [ ] `cd frontend && npx tsc --noEmit && npm run lint` passes with zero errors.
- [ ] GitHub Actions CI pipeline is green on `master`.

## 2. Live External Integration Dry-Runs
- [ ] **Stripe Live**: Complete a real €79 excl. VAT (`SME_UNLOCK`) and €299 excl. VAT (`CABINET_PASS`) checkout; verify webhook delivery (`200 OK`), job unlock (`16+` DINUM enrichment), and B2B VAT invoice generation.
- [ ] **Chorus Pro Annuaire**: Upload a generated `.txt` chunk (`<= 5,000` SIRENs, `<= 900 KB`) to `facturation.chorus-pro.gouv.fr`, download the result CSV, and re-import via `POST /api/v1/jobs/{id}/annuaire-import`.
- [ ] **Vertex AI EU (`europe-west9`)**: Run real PDF audit benchmark on 10 native PDFs and 5 scanned/skewed 200 DPI PDFs; verify `>= 95%` recall on the 4 CGI 2027 mentions.
- [ ] **Brevo Magic Link**: Verify inbox delivery (Gmail, Outlook, OVH) with SPF/DKIM/DMARC passing.

## 3. Regulatory & Normative Checks
- [ ] Upgrade FNFE-MPE Schematron artifacts in `backend/assets/schematron/` from `v1.4.4` to `v1.5` (AFNOR XP Z12-012 v1.5).
- [ ] Verify non-PA *Solution Compatible* disclaimer appears on all pages, PDF audit reports, and legal notices.
- [ ] Complete all publisher fields in `frontend/src/app/mentions-legales/page.tsx`.

## 4. Security, RGPD & Accessibility
- [ ] Verify `APP_ENV=production`, `COOKIE_SECURE=true`, HSTS, and `MAX_UPLOAD_BYTES=26214400` (25 MB).
- [ ] Verify Scaleway S3 `capfacture-ephemeral` 24-hour lifecycle expiration rule is active.
- [ ] Verify desktop (`1440px`) and mobile (`390px`) layouts have zero horizontal overflow and pass WCAG 2.1 AA / RGAA contrast checks.
