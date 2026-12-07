import pytest
from pydantic import ValidationError

from app.core.config import Settings


def test_config_accepts_postgres_and_parses_csv_origins():
    config = Settings(_env_file=None, database_url="postgresql+psycopg://u:p@localhost/db",
                      cors_origins="http://localhost:5173, https://example.test")
    assert config.cors_origins == ["http://localhost:5173", "https://example.test"]


def test_config_rejects_same_database_for_tests():
    with pytest.raises(ValidationError):
        Settings(_env_file=None, database_url="postgresql+psycopg://u:p@localhost/db",
                 test_database_url="postgresql+psycopg://u:q@localhost/db")


def test_production_requires_secure_session_cookie():
    with pytest.raises(ValidationError):
        Settings(_env_file=None, database_url="postgresql+psycopg://u:p@localhost/db",
                 app_env="production", session_cookie_secure=False)


def test_config_rejects_nonpositive_session_lifetime():
    with pytest.raises(ValidationError):
        Settings(_env_file=None, database_url="postgresql+psycopg://u:p@localhost/db",
                 session_ttl_minutes=0)
