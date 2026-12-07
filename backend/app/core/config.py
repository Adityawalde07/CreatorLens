"""Application configuration loaded from environment variables via pydantic-settings."""

from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed application settings documented in docs/environment.md."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=True,
    )

    # Core
    APP_ENV: Literal["local", "staging", "production", "test"] = "local"
    APP_BASE_URL: str = "http://localhost:8000"
    FRONTEND_URL: str = "http://localhost:5173"
    CORS_ORIGINS: str = "http://localhost:5173"
    COOKIE_DOMAIN: str | None = None
    SECRET_KEY: str = "local-dev-secret-key-change-in-production-at-least-64-chars-long-0000"  # noqa: E501, S105
    LOG_LEVEL: str = "INFO"
    DEMO_MODE_ENABLED: bool = True

    # Data & Storage
    DATABASE_URL: str = "postgresql+psycopg://creatorlens:creatorlens@localhost:5432/creatorlens"
    REDIS_URL: str = "redis://localhost:6379/0"
    STORAGE_BACKEND: Literal["local", "s3"] = "local"
    STORAGE_LOCAL_DIR: str = "./storage_local"
    OBJECT_STORAGE_BUCKET: str = ""
    OBJECT_STORAGE_ENDPOINT: str = ""
    OBJECT_STORAGE_ACCESS_KEY: str = ""
    OBJECT_STORAGE_SECRET_KEY: str = ""

    # Security
    TOKEN_ENCRYPTION_KEYS: str = "k1:MDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDA="  # noqa: E501, S105
    ARGON2_TIME_COST: int = 2
    ARGON2_MEMORY_COST: int = 65536
    ARGON2_PARALLELISM: int = 1
    RATE_LIMIT_DEFAULT: str = "100/minute"
    RATE_LIMIT_AUTH: str = "10/minute"
    SESSION_ACCESS_TTL_MIN: int = 15
    SESSION_REFRESH_TTL_DAYS: int = 30

    # Integrations & Feature flags
    INTEGRATIONS_MODE: Literal["mock", "live"] = "mock"
    GOOGLE_CLIENT_ID: str = ""
    GOOGLE_CLIENT_SECRET: str = ""
    GOOGLE_REDIRECT_URI: str = "http://localhost:8000/api/v1/integrations/youtube/callback"
    GOOGLE_AUTH_REDIRECT_URI: str = "http://localhost:8000/api/v1/auth/google/callback"
    YOUTUBE_SCOPES: str = (
        "https://www.googleapis.com/auth/youtube.readonly "
        "https://www.googleapis.com/auth/yt-analytics.readonly"
    )
    META_APP_ID: str = ""
    META_APP_SECRET: str = ""
    META_REDIRECT_URI: str = "http://localhost:8000/api/v1/integrations/instagram/callback"
    FEATURE_INSTAGRAM: bool = False
    FEATURE_BENCHMARKING: bool = False
    FEATURE_GOOGLE_SIGNIN: bool = False

    # AI & ML
    LLM_PROVIDER: Literal["fake", "anthropic", "openai", "gemini"] = "fake"
    LLM_API_KEY: str = ""
    LLM_MODEL_DEFAULT: str = ""
    LLM_MODEL_FAST: str = ""
    LLM_MAX_TOKENS: int = 1024
    LLM_TIMEOUT_S: int = 30
    AI_MONTHLY_QUOTA_FREE: int = 50000
    AI_MONTHLY_QUOTA_PAID: int = 500000
    EMBEDDING_PROVIDER: Literal["stub", "local"] = "stub"
    EMBEDDING_MODEL: str = "intfloat/multilingual-e5-small"
    MODEL_REGISTRY_PATH: str = "./ml/artifacts"

    # Email & Monitoring
    SMTP_HOST: str = "localhost"
    SMTP_PORT: int = 1025
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    EMAIL_FROM: str = "no-reply@creatorlens.local"
    SENTRY_DSN: str = ""
    ENABLE_METRICS: bool = False

    @field_validator("COOKIE_DOMAIN", mode="before")
    @classmethod
    def _empty_cookie_domain_to_none(cls, value: str | None) -> str | None:
        if value is not None and value.strip() == "":
            return None
        return value

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def is_production(self) -> bool:
        return self.APP_ENV == "production"

    @model_validator(mode="after")
    def _validate_non_local_secrets(self) -> Settings:
        if self.APP_ENV in ("staging", "production"):
            if (
                "change-me" in self.SECRET_KEY
                or "local-dev" in self.SECRET_KEY
                or len(self.SECRET_KEY) < 32
            ):
                raise ValueError(
                    "SECRET_KEY must be set to a strong non-default secret in staging/production"
                )
            if "MDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDA=" in self.TOKEN_ENCRYPTION_KEYS:
                raise ValueError("TOKEN_ENCRYPTION_KEYS cannot use the development placeholder")
            if "*" in self.cors_origins_list:
                raise ValueError("CORS_ORIGINS must not contain '*' in staging/production")
        return self


@lru_cache
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()
