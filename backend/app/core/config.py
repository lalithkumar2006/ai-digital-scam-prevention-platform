from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


ROOT_DIR = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(ROOT_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "AegisScam AI — Digital Scam Prevention Platform"
    APP_ENV: str = "development"
    DEBUG: bool = False
    API_V1_PREFIX: str = "/api/v1"
    FRONTEND_URL: str = "http://localhost:5173"
    BACKEND_CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    SECRET_KEY: str = "dev-insecure-change-in-production-32-chars-minimum"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    POSTGRES_HOST: str = "127.0.0.1"
    POSTGRES_PORT: int = 5432
    POSTGRES_DB: str = "digital_scam_prevention_db"
    POSTGRES_USER: str = "postgres"
    POSTGRES_PASSWORD: str = ""
    DATABASE_URL: str = "postgresql+psycopg://postgres:postgres@127.0.0.1:5432/digital_scam_prevention_db"

    REDIS_URL: str = "redis://127.0.0.1:6379/0"
    USE_IN_MEMORY_CACHE_FALLBACK: bool = True

    GOOGLE_SAFE_BROWSING_API_KEY: str = ""
    VIRUSTOTAL_API_KEY: str = ""
    ABUSEIPDB_API_KEY: str = ""
    URLHAUS_AUTH_KEY: str = ""
    PHISHTANK_APP_KEY: str = ""
    OPENPHISH_FEED_URL: str = "https://openphish.com/feed.txt"
    CERT_IN_FEED_URL: str = "https://www.cert-in.org.in/s2cMainServlet?pageid=PUBVLNOTES01"
    THREAT_INTEL_TIMEOUT_SECONDS: int = 6
    THREAT_INTEL_CACHE_TTL_SECONDS: int = 1800

    MICROSOFT_TENANT_ID: str = "common"
    MICROSOFT_CLIENT_ID: str = ""
    MICROSOFT_CLIENT_SECRET: str = ""
    MICROSOFT_REDIRECT_URI: str = "http://localhost:8000/api/v1/excel/oauth/callback"
    MICROSOFT_ONEDRIVE_FOLDER_PATH: str = "/AegisScam/Digital_Scam_Prevention_Database.xlsx"
    MICROSOFT_WEBHOOK_SECRET: str = ""
    EXCEL_LOCAL_EXPORT_DIR: str = str(ROOT_DIR / "excel_integration" / "exports")
    EXCEL_RECONCILE_INTERVAL_SECONDS: int = 120

    ML_ARTIFACTS_DIR: str = str(ROOT_DIR / "ml_models" / "artifacts")

    @field_validator("DATABASE_URL", mode="before")
    @classmethod
    def normalize_database_url(cls, value: str) -> str:
        url = (value or "").strip()
        if url.startswith("postgres://"):
            return "postgresql+psycopg://" + url[len("postgres://") :]
        if url.startswith("postgresql://"):
            return "postgresql+psycopg://" + url[len("postgresql://") :]
        return url

    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.BACKEND_CORS_ORIGINS.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
