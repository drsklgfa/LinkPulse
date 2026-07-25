from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent


def _as_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True, slots=True)
class Settings:
    app_name: str = os.getenv("APP_NAME", "LinkPulse Studio")
    app_version: str = os.getenv("APP_VERSION", "1.0.0")
    app_env: str = os.getenv("APP_ENV", "development")
    host: str = os.getenv("HOST", "0.0.0.0")
    port: int = int(os.getenv("PORT", "8000"))
    secret_key: str = os.getenv("SECRET_KEY", "dev-only-change-this-secret-key")
    database_url: str = os.getenv(
        "DATABASE_URL", f"sqlite:///{BASE_DIR / 'data' / 'linkpulse.db'}"
    )
    redis_url: str | None = os.getenv("REDIS_URL") or None
    public_base_url: str = os.getenv("PUBLIC_BASE_URL", "http://localhost:8000")
    cors_origins: str = os.getenv("CORS_ORIGINS", "http://localhost:8000")
    access_token_minutes: int = int(os.getenv("ACCESS_TOKEN_MINUTES", "30"))
    refresh_token_days: int = int(os.getenv("REFRESH_TOKEN_DAYS", "14"))
    cache_ttl_seconds: int = int(os.getenv("CACHE_TTL_SECONDS", "300"))
    rate_limit_per_minute: int = int(os.getenv("RATE_LIMIT_PER_MINUTE", "180"))
    process_jobs_inline: bool = _as_bool(os.getenv("PROCESS_JOBS_INLINE"), False)
    allow_private_targets: bool = _as_bool(os.getenv("ALLOW_PRIVATE_TARGETS"), False)
    demo_seed_enabled: bool = _as_bool(os.getenv("DEMO_SEED_ENABLED"), True)
    demo_email: str = os.getenv("DEMO_EMAIL", "demo@linkpulse.local")
    demo_password: str = os.getenv("DEMO_PASSWORD", "Demo123!")
    admin_email: str = os.getenv("ADMIN_EMAIL", "admin@linkpulse.local")
    admin_password: str = os.getenv("ADMIN_PASSWORD", "Admin123!")
    trusted_proxy_headers: bool = _as_bool(os.getenv("TRUSTED_PROXY_HEADERS"), True)

    @property
    def is_production(self) -> bool:
        return self.app_env.lower() == "production"

    @property
    def allowed_origins(self) -> list[str]:
        return [item.strip() for item in self.cors_origins.split(",") if item.strip()]

    def validate(self) -> None:
        if self.is_production and self.secret_key == "dev-only-change-this-secret-key":
            raise RuntimeError("SECRET_KEY must be changed in production")
        if len(self.secret_key) < 24:
            raise RuntimeError("SECRET_KEY must contain at least 24 characters")


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    settings = Settings()
    settings.validate()
    return settings
