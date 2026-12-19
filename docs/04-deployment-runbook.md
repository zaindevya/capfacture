# Production Deployment & Operations Runbook — CapFacture

**Version:** 1.0  
**Date:** December 19, 2026  
**Target Stack:** Scaleway VPS (`fr-par`), Docker Compose (`docker-compose.prod.yml`), Caddy, PostgreSQL 16, Scaleway Object Storage (`fr-par`), Vertex AI EU (`europe-west9`), Stripe, Brevo.

---

## 1. Prerequisites & Infrastructure

1. **EU VPS (`fr-par`)**: Ubuntu 24.04 LTS, 4 GB RAM, 40 GB SSD, Docker + Docker Compose v2, ports `80` and `443` open.
2. **DNS**: Point `APP_DOMAIN` (e.g., `app.capfacture.fr`) `A` record to the VPS public IPv4.
3. **Scaleway Object Storage (`fr-par`)**:
   - Create `capfacture-ephemeral` with a **24-hour lifecycle expiration rule** (`Expiration: Days = 1`).
   - Create `capfacture-branding` **without** expiration (stores Cabinet logos).
4. **Google Cloud Vertex AI (`europe-west9`, Paris)**:
   - Enable Vertex AI API; create a service account with `roles/aiplatform.user`.
   - Download the JSON key to `./secrets/gcp-sa.json` on the VPS (`chmod 600 ./secrets/gcp-sa.json`).
5. **Stripe Live**:
   - Create two one-time products/prices: **79 € HT** (`STRIPE_PRICE_SME_UNLOCK`) and **299 € HT** (`STRIPE_PRICE_CABINET_PASS`).
   - Enable **Stripe Tax / B2B VAT** automatic calculation.
   - Register webhook endpoint `https://app.capfacture.fr/api/v1/webhooks/stripe` listening to `checkout.session.completed` and `checkout.session.async_payment_succeeded`.
6. **Brevo (EU)**: Verify sender domain (`no-reply@capfacture.fr`) with SPF, DKIM, and DMARC.

---

## 2. First-Time Deployment

```bash
cp .env.prod.example .env.prod
# Fill all REPLACE_WITH_* secrets, strong 64-char ANON_SESSION_SECRET and JWT_SECRET,
# COOKIE_SECURE=true, APP_ENV=production, and MAX_UPLOAD_BYTES=26214400.

docker compose -f docker-compose.prod.yml up -d --build
```

The `migrate` one-shot service automatically runs `alembic upgrade head` and `python -m app.worker.ensure_schema` before `backend` and `worker` start.

### Post-Deploy Verification
```bash
curl -fsS https://app.capfacture.fr/health
# Expected: {"status":"ok","database":"ok"}

docker compose -f docker-compose.prod.yml ps
# Confirm backend, worker, postgres, caddy, and frontend are healthy/running.
```

---

## 3. Operations & Incident Playbooks

- **Fail-Closed Startup**: If `APP_ENV=production` is set with `LLM_PROVIDER=mock`, missing `GCP_PROJECT_ID`, default MinIO credentials, or empty Stripe keys, `backend` and `worker` intentionally refuse to start.
- **`CRITICAL EXPIRED_AT_PAYMENT` Log**: Occurs if a user completes Stripe checkout after their 24h job expired. The job is marked `FAILED`; issue a manual Stripe refund for that `payment_intent` / `session_id` and notify the user.
- **DINUM `429` / Outage**: The AIMD token-bucket backs off automatically (`Retry-After`, floor `1.0 req/s`). Rows exceeding 5 retries are marked `DINUM_UNAVAILABLE` without failing the job.
- **Stale Jobs**: `recover_stale_jobs` runs every 10 minutes and re-enqueues (up to 2 attempts) or fails jobs stuck in `RUNNING` for > 30 minutes.
- **Zero-PII Logs**: Never enable debug payload logging in production; logs record `job_id`, counts, and timings only.
- **PostgreSQL Backup**:
  ```bash
  docker exec capfacture_pg_prod pg_dump -U capfacture capfacture | gzip > backup_$(date +%F).sql.gz
  ```
- **Zero-Downtime Update**:
  ```bash
  git pull && docker compose -f docker-compose.prod.yml up -d --build
  ```
