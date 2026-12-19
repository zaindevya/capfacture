from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "postgresql://facture:facture_dev_password@localhost:5432/facture_preflight"
    s3_endpoint_url: str = "http://localhost:9000"
    s3_access_key: str = "minioadmin"
    s3_secret_key: str = "minioadmin_dev_password"
    s3_bucket: str = "facture-preflight-ephemeral"


settings = Settings()
