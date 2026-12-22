from typing import Literal

from pydantic import model_validator
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = (
        "postgresql+asyncpg://tierscheck:tierscheck_dev_password@localhost:5432/tierscheck"
    )
    s3_endpoint_url: str = "http://localhost:9000"
    s3_access_key: str = "minioadmin"
    s3_secret_key: str = "minioadmin_dev_password"
    s3_ephemeral_bucket: str = "tierscheck-ephemeral"
    s3_branding_bucket: str = "tierscheck-branding"
    s3_region: str = "fr-par"
    app_env: str = "development"
    frontend_origin: str = "http://localhost:3000"
    dinum_user_agent: str = "TiersCheck-Preflight/0.1 (contact@tierscheck.fr)"
    dinum_base_url: str = "https://recherche-entreprises.api.gouv.fr"
    anon_session_secret: str = "change-me-in-production"
    jwt_secret: str = "change-me-jwt-in-production"
    jwt_ttl_seconds: int = 7 * 24 * 3600
    magic_link_ttl_minutes: int = 15
    cookie_secure: bool = False
    email_provider: Literal["smtp", "brevo"] = "smtp"
    email_from: str = "no-reply@tierscheck.fr"
    email_from_name: str = "TiersCheck"
    smtp_host: str = "localhost"
    smtp_port: int = 1025
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_use_tls: bool = False
    brevo_api_key: str = ""
    brevo_api_url: str = "https://api.brevo.com/v3/smtp/email"
    free_preview_limit: int = 100
    sse_poll_interval_seconds: float = 0.5
    max_upload_bytes: int = 25 * 1024 * 1024
    max_csv_rows: int = 50_000
    max_logo_bytes: int = 2 * 1024 * 1024
    max_pdf_bytes: int = 10 * 1024 * 1024
    max_pdf_pages: int = 20
    llm_provider: Literal["vertex_eu", "mock"] = "mock"
    gcp_project_id: str = ""
    vertex_location: str = "europe-west9"
    gemini_model: str = "gemini-2.5-flash"
    llm_timeout_seconds: float = 30.0
    stripe_secret_key: str = ""
    stripe_webhook_secret: str = ""
    stripe_price_pme_pass: str = ""
    stripe_price_cabinet_pass: str = ""
    pme_pdf_audit_limit: int = 10
    stripe_success_url: str = ""
    stripe_cancel_url: str = ""
    cabinet_pass_expiry: str = "2027-10-31T23:59:59Z"
    # In-memory sliding-window rate limits (per API process; Caddy is the single trusted proxy).
    rate_limit_enabled: bool = True
    rate_limit_window_seconds: int = 15 * 60
    rate_limit_magic_link_per_ip: int = 5
    rate_limit_magic_link_per_email: int = 3
    rate_limit_pdf_audit_per_ip: int = 3
    rate_limit_pdf_audit_window_seconds: int = 3600
    rate_limit_upload_per_ip: int = 20
    rate_limit_free_csv_per_ip: int = 5
    rate_limit_free_csv_window_seconds: int = 24 * 3600

    @model_validator(mode="after")
    def _reject_insecure_production_config(self) -> "Settings":
        """Fail fast when a production deployment keeps development defaults."""
        if self.app_env.lower() == "production":
            if self.anon_session_secret == "change-me-in-production" or (
                len(self.anon_session_secret) < 32
            ):
                raise ValueError(
                    "ANON_SESSION_SECRET doit être un secret robuste (32+ caractères)."
                )
            if self.jwt_secret == "change-me-jwt-in-production" or len(self.jwt_secret) < 32:
                raise ValueError("JWT_SECRET doit être un secret robuste (32+ caractères).")
            if not self.cookie_secure:
                raise ValueError("COOKIE_SECURE doit être activé en production.")
            if self.llm_provider == "mock":
                raise ValueError(
                    "LLM_PROVIDER=mock est interdit en production (utiliser vertex_eu)."
                )
            if self.llm_provider == "vertex_eu" and not self.gcp_project_id.strip():
                raise ValueError(
                    "GCP_PROJECT_ID est requis en production avec LLM_PROVIDER=vertex_eu."
                )
            if (
                self.s3_access_key == "minioadmin"
                or self.s3_secret_key == "minioadmin_dev_password"
                or "localhost" in self.s3_endpoint_url
            ):
                raise ValueError(
                    "Les identifiants ou l'endpoint S3 de développement (MinIO/localhost) "
                    "sont interdits en production."
                )
            if not self.stripe_secret_key.strip() or not self.stripe_webhook_secret.strip():
                raise ValueError(
                    "STRIPE_SECRET_KEY et STRIPE_WEBHOOK_SECRET sont requis en production."
                )
        return self

    @property
    def procrastinate_database_url(self) -> str:
        """Return a psycopg-compatible PostgreSQL DSN."""
        if self.database_url.startswith("postgresql+asyncpg://"):
            return self.database_url.replace("postgresql+asyncpg://", "postgresql://", 1)
        return self.database_url


settings = Settings()
