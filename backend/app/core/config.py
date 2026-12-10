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

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
