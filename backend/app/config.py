from typing import Literal

from pydantic import model_validator
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = (
        "postgresql+asyncpg://capfacture:capfacture_dev_password@localhost:5432/capfacture"
    )
    s3_endpoint_url: str = "http://localhost:9000"
    s3_access_key: str = "minioadmin"
    s3_secret_key: str = "minioadmin_dev_password"
    s3_ephemeral_bucket: str = "capfacture-ephemeral"
    s3_branding_bucket: str = "capfacture-branding"
    s3_region: str = "fr-par"
    app_env: str = "development"
    frontend_origin: str = "http://localhost:3000"
    dinum_user_agent: str = "CapFacture-Preflight/0.1 (contact@capfacture.fr)"
    dinum_base_url: str = "https://recherche-entreprises.api.gouv.fr"
    anon_session_secret: str = "change-me-in-production"
    jwt_secret: str = "change-me-jwt-in-production"
    jwt_ttl_seconds: int = 7 * 24 * 3600
    magic_link_ttl_minutes: int = 15
    cookie_secure: bool = False
    email_provider: Literal["smtp", "brevo"] = "smtp"
    email_from: str = "no-reply@capfacture.fr"
    email_from_name: str = "CapFacture"
    smtp_host: str = "localhost"
    smtp_port: int = 1025
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_use_tls: bool = False
    brevo_api_key: str = ""
    brevo_api_url: str = "https://api.brevo.com/v3/smtp/email"
    free_preview_limit: int = 15
    sse_poll_interval_seconds: float = 0.5
    max_upload_bytes: int = 20 * 1024 * 1024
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
    stripe_price_sme_unlock: str = ""
    stripe_price_cabinet_pass: str = ""
    stripe_success_url: str = ""
    stripe_cancel_url: str = ""
    cabinet_pass_expiry: str = "2027-10-31T23:59:59Z"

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
        return self

    @property
    def procrastinate_database_url(self) -> str:
        """Return a psycopg-compatible PostgreSQL DSN."""
        if self.database_url.startswith("postgresql+asyncpg://"):
            return self.database_url.replace("postgresql+asyncpg://", "postgresql://", 1)
        return self.database_url


settings = Settings()
