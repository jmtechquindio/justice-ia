from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuración base de JUSTICE-IA cargada desde variables de entorno."""

    app_env: str = "dev"
    app_name: str = "justice-ia"
    api_v1_prefix: str = "/api/v1"
    cors_origins: str = "http://localhost:5173"

    database_url: str = "sqlite+aiosqlite:///./justice_ia_dev.db"
    redis_url: str = "redis://localhost:6379/0"

    jwt_secret_key: str = "dev-only-insecure-change-in-prod-min-32-chars"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 15
    refresh_token_expire_days: int = 7

    google_client_id: str = ""
    groq_api_key: str = ""
    gemini_api_key: str = ""

    @field_validator("database_url", mode="before")
    @classmethod
    def normalize_async_db_url(cls, value: str) -> str:
        """Convierte URLs estándar (Neon/Railway) al formato compatible con SQLAlchemy + asyncpg."""
        if value.startswith("postgres://"):
            value = value.replace("postgres://", "postgresql+asyncpg://", 1)
        elif value.startswith("postgresql://"):
            value = value.replace("postgresql://", "postgresql+asyncpg://", 1)

        if value.startswith("postgresql+asyncpg://"):
            parsed = urlparse(value)
            query_params = dict(parse_qsl(parsed.query))
            query_params.pop("channel_binding", None)
            if "sslmode" in query_params:
                sslmode = query_params.pop("sslmode")
                if sslmode in {"require", "verify-ca", "verify-full"}:
                    query_params["ssl"] = "require"
            value = urlunparse(parsed._replace(query=urlencode(query_params)))
        return value

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
