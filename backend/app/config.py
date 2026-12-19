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
    dinum_user_agent: str = "CapFacture-Preflight/0.1 (contact@capfacture.fr)"
    anon_session_secret: str = "change-me-in-production"


settings = Settings()
