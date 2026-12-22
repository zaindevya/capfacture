# Production Deployment & Operations Runbook — TiersCheck

**Version:** 1.1  
**Date:** December 22, 2026  
**Target Stack:** Scaleway VPS (`fr-par`), Docker Compose (`docker-compose.prod.yml`), Caddy, PostgreSQL 16, Scaleway Object Storage (`fr-par`), Vertex AI EU (`europe-west9`), Stripe, Brevo.

---

## 1. Prerequisites & Infrastructure

1. **EU VPS (`fr-par`)**: Ubuntu 24.04 LTS, 4 GB RAM, 40 GB SSD, Docker + Docker Compose v2, ports `80` and `443` open.
2. **DNS**: Point `APP_DOMAIN` (e.g., `app.tierscheck.fr`) `A` record to the VPS public IPv4.
3. **Scaleway Object Storage (`fr-par`)**:
   - Create `tierscheck-ephemeral` with a **24-hour lifecycle expiration rule** (`Expiration: Days = 1`).
   - Create `tierscheck-branding` **without** expiration (stores Cabinet logos).
4. **Google Cloud Vertex AI (`europe-west9`, Paris)**:
   - Enable Vertex AI API; create a service account with `roles/aiplatform.user`.
   - Download the JSON key to `./secrets/gcp-sa.json` on the VPS (`chmod 600 ./secrets/gcp-sa.json`).
5. **Stripe Live**:
   - Create two one-time products/prices: **49 € HT** (`STRIPE_PRICE_PME_PASS`) and **299 € HT** (`STRIPE_PRICE_CABINET_PASS`).
   - Enable **Stripe Tax / B2B VAT** automatic calculation.
   - Register webhook endpoint `https://app.tierscheck.fr/api/v1/webhooks/stripe` listening to `checkout.session.completed` and `checkout.session.async_payment_succeeded`.
6. **Brevo (EU)**: Verify sender domain (`no-reply@tierscheck.fr`) with SPF, DKIM, and DMARC.

---

## 2. First-Time Deployment

```bash
cp .env.prod.example .env.prod
# Fill all REPLACE_WITH_* secrets, strong 64-char ANON_SESSION_SECRET and JWT_SECRET,
# COOKIE_SECURE=true, APP_ENV=production, MAX_UPLOAD_BYTES=26214400 (25 MB),
# MAX_CSV_ROWS=50000 (default), and a descriptive DINUM_USER_AGENT.

docker compose -f docker-compose.prod.yml up -d --build
```

The `migrate` one-shot service automatically runs `alembic upgrade head` and `python -m app.worker.ensure_schema` before `backend` and `worker` start.

### Post-Deploy Verification
```bash
curl -fsS https://app.tierscheck.fr/health
# Expected: {"status":"ok","database":"ok"}

curl -fsSI https://app.tierscheck.fr/samples/clients_exemple.csv
curl -fsSI https://app.tierscheck.fr/sitemap.xml
curl -fsSI https://app.tierscheck.fr/robots.txt
# Expected: HTTP 200 on all static sample & SEO assets

docker compose -f docker-compose.prod.yml ps
# Confirm backend, worker (procrastinate healthchecks), postgres, caddy, and frontend are healthy/running.
```

---

## 3. Operations & Incident Playbooks

- **Fail-Closed Startup**: If `APP_ENV=production` is set with `LLM_PROVIDER=mock`, missing `GCP_PROJECT_ID`, default MinIO credentials, or empty Stripe keys, `backend` and `worker` intentionally refuse to start.
- **`CRITICAL EXPIRED_AT_PAYMENT` Log**: Occurs if a user completes Stripe checkout after their 24h job expired. The job is marked `FAILED`; issue a manual Stripe refund for that `payment_intent` / `session_id` and notify the user.
- **DINUM `429` / Outage**: The AIMD token-bucket backs off automatically (`Retry-After`, floor `1.0 req/s`). Rows exceeding 5 retries are marked `DINUM_UNAVAILABLE` without failing the job.
- **Stale Jobs**: `recover_stale_jobs` runs every 10 minutes and re-enqueues (up to 2 attempts) or fails jobs stuck in `RUNNING` for > 30 minutes.
- **Zero-PII Logs**: Never enable debug payload logging in production; logs record `job_id`, counts, and timings only.
- **PostgreSQL Backup & Restore**:
  ```bash
  # Backup
  docker exec tierscheck_pg_prod pg_dump -U tierscheck tierscheck | gzip > backup_$(date +%F).sql.gz

  # Restore (verify on a staging DB before touching production)
  gunzip -c backup_YYYY-MM-DD.sql.gz | docker exec -i tierscheck_pg_prod psql -U tierscheck tierscheck
  ```
- **Zero-Downtime Update & Rollback**:
  ```bash
  # Update
  git pull && docker compose -f docker-compose.prod.yml up -d --build

  # Rollback to a previous tag or commit
  git checkout <previous-tag-or-sha> && docker compose -f docker-compose.prod.yml up -d --build
  ```
