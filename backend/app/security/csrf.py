from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
import time

from app.core.config import settings

_process_key = secrets.token_bytes(32)
PREAUTH_TTL_SECONDS = 900


def _key() -> bytes:
    configured = settings.csrf_signing_key
    return configured.encode("utf-8") if configured else _process_key


def create_preauth_csrf_token(now: int | None = None) -> str:
    timestamp = str(now if now is not None else int(time.time()))
    nonce = secrets.token_urlsafe(24)
    payload = f"{timestamp}.{nonce}"
    signature = hmac.new(_key(), payload.encode(), hashlib.sha256).digest()
    encoded = base64.urlsafe_b64encode(signature).decode().rstrip("=")
    return f"{payload}.{encoded}"


def derive_session_csrf_token(session_token: str) -> str:
    """Stable per-session CSRF value so reloads can restore it without storing it raw."""
    return hmac.new(_key(), f"session-csrf:{session_token}".encode(), hashlib.sha256).hexdigest()


def verify_preauth_csrf_token(token: str | None, now: int | None = None) -> bool:
    if not token or len(token) > 256:
        return False
    try:
        timestamp_text, nonce, provided = token.split(".", 2)
        timestamp = int(timestamp_text)
    except (ValueError, TypeError):
        return False
    moment = now if now is not None else int(time.time())
    if not nonce or timestamp > moment + 30 or moment - timestamp > PREAUTH_TTL_SECONDS:
        return False
    payload = f"{timestamp_text}.{nonce}"
    expected = base64.urlsafe_b64encode(hmac.new(_key(), payload.encode(), hashlib.sha256).digest()).decode().rstrip("=")
    return hmac.compare_digest(provided, expected)
