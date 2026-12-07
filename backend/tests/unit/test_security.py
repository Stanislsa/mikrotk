from fastapi import Response

from app.core.config import Settings
from app.security.passwords import hash_password, verify_password
from app.security.sessions import (
    clear_session_cookie, generate_csrf_token, generate_session_token, hash_token,
    session_expiry, set_session_cookie, set_csrf_cookie, validate_csrf_token,
    validate_session_csrf_token, verify_token,
)


def test_argon2id_hash_and_verify():
    encoded = hash_password("correct-horse-battery-42")
    assert encoded.startswith("$argon2id$")
    assert verify_password("correct-horse-battery-42", encoded)
    assert not verify_password("wrong", encoded)


def test_opaque_secrets_are_random_and_stored_as_hashes():
    session_token, csrf = generate_session_token(), generate_csrf_token()
    assert session_token != generate_session_token()
    assert len(hash_token(session_token)) == 64
    assert verify_token(session_token, hash_token(session_token))
    assert not verify_token("wrong", hash_token(session_token))
    assert validate_csrf_token(csrf, csrf)
    assert not validate_csrf_token(csrf, "wrong")
    assert validate_session_csrf_token(csrf, hash_token(csrf))
    assert not validate_session_csrf_token("wrong", hash_token(csrf))


def test_cookie_security_and_expiry():
    config = Settings(database_url="postgresql+psycopg://x:y@localhost/test", session_cookie_secure=True)
    response = Response()
    set_session_cookie(response, "opaque", config)
    header = response.headers["set-cookie"].lower()
    assert "httponly" in header and "secure" in header and "samesite=strict" in header
    set_csrf_cookie(response, "csrf", config)
    assert "httponly" not in response.headers.getlist("set-cookie")[1].lower()
    clear_session_cookie(response, config)
    assert session_expiry(config).tzinfo is not None
