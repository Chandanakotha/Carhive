import json
import secrets

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    PROJECT_NAME: str = "CarHive API"
    API_V1_STR: str = "/api/v1"
    SECRET_KEY: str = Field(default="", validate_default=True)
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24

    SQLALCHEMY_DATABASE_URI: str = Field(default="", validate_default=True)
    DB_SSL: bool = True
    SEED_DEMO_DATA: bool = True

    BACKEND_CORS_ORIGINS: str = ""

    model_config = SettingsConfigDict(case_sensitive=True, env_file=".env", extra="ignore")

    @field_validator("SECRET_KEY")
    @classmethod
    def default_secret_key(cls, value: str) -> str:
        # A random key is safer than a known default: tokens cannot be forged.
        return value or secrets.token_urlsafe(48)

    @field_validator("SQLALCHEMY_DATABASE_URI")
    @classmethod
    def async_driver(cls, value: str) -> str:
        if not value:
            return "sqlite+aiosqlite:///./carhive.db"
        # Hosting services give "postgres://..." links; SQLAlchemy needs the async driver named.
        for prefix in ("postgres://", "postgresql://"):
            if value.startswith(prefix):
                return "postgresql+asyncpg://" + value[len(prefix):]
        return value

    @property
    def cors_origins(self) -> list[str]:
        """Accepts a comma-separated list or a JSON list."""
        text = self.BACKEND_CORS_ORIGINS.strip()
        origins = json.loads(text) if text.startswith("[") else text.split(",")
        return [origin.strip().rstrip("/") for origin in origins if origin.strip()] or ["*"]


settings = Settings()
