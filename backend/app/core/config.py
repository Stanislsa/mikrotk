from __future__ import annotations

from pathlib import Path
from typing import Literal

from cryptography.fernet import Fernet
from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import make_url

BACKEND_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """Configuration lue depuis l'environnement et le .env du backend."""

    model_config = SettingsConfigDict(
        env_file=BACKEND_ROOT / ".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
        validate_default=True,
        env_nested_delimiter=",",
    )

    app_env: Literal["development", "test", "production"] = "development"
    database_url: str
    test_database_url: str | None = None
    api_v1_prefix: str = "/api/v1"
    cors_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]
    db_pool_size: int = Field(default=5, ge=1, le=100)
    db_max_overflow: int = Field(default=5, ge=0, le=100)
    db_pool_timeout: int = Field(default=10, ge=1)
    db_pool_recycle: int = Field(default=1800, ge=1)
    db_connect_timeout: int = Field(default=5, ge=1)
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    session_cookie_name: str = "mikrotik_session"
    session_cookie_secure: bool = False
    session_cookie_samesite: Literal["strict", "lax"] = "strict"
    session_ttl_minutes: int = Field(default=60, ge=1, le=43200)
    csrf_signing_key: str | None = None
    fernet_key: SecretStr | None = Field(default=None, repr=False)
    login_attempts_per_identity: int = Field(default=5, ge=1, le=100)
    login_attempts_per_ip: int = Field(default=20, ge=1, le=500)
    login_rate_window_seconds: int = Field(default=900, ge=30, le=86400)
    internal_api_key: str | None = Field(default=None, repr=False)
    allowed_router_ips: str = Field(default="", description="Liste d'IPs autorisées séparées par des virgules")
    internal_radius_rate_limit: int = Field(default=100, ge=1, le=1000)

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, value):
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value

    @field_validator("database_url", "test_database_url")
    @classmethod
    def validate_postgres_url(cls, value: str | None) -> str | None:
        if value is None or value == "":
            return None
        try:
            url = make_url(value)
        except (TypeError, ValueError) as exc:
            raise ValueError("L'URL PostgreSQL est invalide.") from exc
        if url.drivername != "postgresql+psycopg":
            raise ValueError("L'URL doit utiliser le pilote postgresql+psycopg.")
        return value

    @field_validator("fernet_key")
    @classmethod
    def validate_fernet_key(cls, value: SecretStr | None) -> SecretStr | None:
        if value is None:
            return value
        try:
            Fernet(value.get_secret_value().encode("ascii"))
        except (ValueError, TypeError, UnicodeEncodeError) as exc:
            raise ValueError("FERNET_KEY doit être une clé Fernet valide.") from exc
        return value

    @model_validator(mode="after")
    def validate_environment_security(self) -> "Settings":
        if self.app_env == "production" and not self.session_cookie_secure:
            raise ValueError("Le cookie de session doit être Secure en production.")
        if self.app_env == "production" and (not self.csrf_signing_key or len(self.csrf_signing_key) < 32):
            raise ValueError("CSRF_SIGNING_KEY doit comporter au moins 32 caractères en production.")
        if self.app_env == "production" and self.fernet_key is None:
            raise ValueError("FERNET_KEY est obligatoire en production.")
        if self.test_database_url:
            app_url = make_url(self.database_url)
            test_url = make_url(self.test_database_url)
            app_target = (app_url.host, app_url.port or 5432, app_url.database)
            test_target = (test_url.host, test_url.port or 5432, test_url.database)
            if app_target == test_target:
                raise ValueError("La base de test doit être distincte de la base applicative.")
        return self


settings = Settings()
