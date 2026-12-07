import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import Response

from app.core.config import Settings, settings

SESSION_TOKEN_BYTES = 32
CSRF_TOKEN_BYTES = 32


def generate_session_token() -> str:
    return secrets.token_urlsafe(SESSION_TOKEN_BYTES)


def generate_csrf_token() -> str:
    return secrets.token_urlsafe(CSRF_TOKEN_BYTES)


def hash_token(token: str) -> str:
    if not token or len(token) > 512:
        raise ValueError("Jeton vide ou trop long.")
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def verify_token(token: str, expected_hash: str) -> bool:
    if not token or len(token) > 512:
        return False
    return hmac.compare_digest(hash_token(token), expected_hash)


def session_expiry(config: Settings = settings, now: datetime | None = None) -> datetime:
    moment = now or datetime.now(timezone.utc)
    if moment.tzinfo is None:
        raise ValueError("La date doit comporter un fuseau horaire.")
    return moment + timedelta(minutes=config.session_ttl_minutes)


def set_session_cookie(response: Response, token: str, config: Settings = settings) -> None:
    response.set_cookie(
        config.session_cookie_name,
        token,
        max_age=config.session_ttl_minutes * 60,
        httponly=True,
        secure=config.session_cookie_secure,
        samesite=config.session_cookie_samesite,
        path="/",
    )


def set_csrf_cookie(response: Response, token: str, config: Settings = settings) -> None:
    """Expose le jeton CSRF au client pour le renvoi dans X-CSRF-Token."""
    response.set_cookie(
        f"{config.session_cookie_name}_csrf",
        token,
        max_age=config.session_ttl_minutes * 60,
        httponly=False,
        secure=config.session_cookie_secure,
        samesite=config.session_cookie_samesite,
        path="/",
    )


def clear_session_cookie(response: Response, config: Settings = settings) -> None:
    response.delete_cookie(
        config.session_cookie_name,
        path="/",
        secure=config.session_cookie_secure,
        httponly=True,
        samesite=config.session_cookie_samesite,
    )
    response.delete_cookie(
        f"{config.session_cookie_name}_csrf",
        path="/",
        secure=config.session_cookie_secure,
        httponly=False,
        samesite=config.session_cookie_samesite,
    )


def validate_csrf_token(cookie_token: str | None, submitted_token: str | None) -> bool:
    if not cookie_token or not submitted_token:
        return False
    return hmac.compare_digest(cookie_token, submitted_token)


def validate_session_csrf_token(submitted_token: str | None, stored_hash: str) -> bool:
    return verify_token(submitted_token or "", stored_hash)
