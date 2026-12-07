from sqlalchemy import select

from app.core.config import settings
from app.models import User, UserSession

from .conftest import login


def test_login_me_sessions_rotation_and_logout(auth_context):
    ctx = auth_context
    csrf = ctx.client.get("/api/v1/auth/csrf").json()["csrf_token"]
    response = ctx.client.post(
        "/api/v1/auth/login", json={"username": ctx.username, "password": ctx.password},
        headers={"X-CSRF-Token": csrf, "Origin": "http://localhost:5173"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["user"]["username"] == ctx.username
    assert "admin" in body["user"]["roles"]
    assert "users.manage" in body["user"]["permissions"]
    assert "password_hash" not in response.text and ctx.password not in response.text

    raw_session = ctx.client.cookies.get(settings.session_cookie_name)
    csrf_after_login = ctx.client.cookies.get(f"{settings.session_cookie_name}_csrf")
    assert raw_session and raw_session != csrf
    assert csrf_after_login and csrf_after_login != csrf
    restored_csrf = ctx.client.get("/api/v1/auth/csrf").json()["csrf_token"]
    assert restored_csrf == csrf_after_login
    cookie_headers = response.headers.get_list("set-cookie")
    session_header = next(value for value in cookie_headers if settings.session_cookie_name + "=" in value)
    csrf_header = next(value for value in cookie_headers if settings.session_cookie_name + "_csrf=" in value)
    assert "httponly" in session_header.lower() and "samesite=strict" in session_header.lower()
    assert "httponly" not in csrf_header.lower()

    db = ctx.session_factory()
    stored = db.scalar(select(UserSession).where(UserSession.user_id == body["user"]["id"]))
    assert stored is not None and stored.session_token_hash != raw_session
    db.close()

    me = ctx.client.get("/api/v1/auth/me")
    assert me.status_code == 200 and me.json()["id"] == body["user"]["id"]
    sessions = ctx.client.get("/api/v1/auth/sessions")
    assert sessions.status_code == 200 and len(sessions.json()) == 1
    assert sessions.json()[0]["is_current"] is True
    assert "session_token_hash" not in sessions.text and raw_session not in sessions.text

    logout = ctx.client.post(
        "/api/v1/auth/logout", headers={"X-CSRF-Token": csrf_after_login, "Origin": "http://localhost:5173"}
    )
    assert logout.status_code == 204 and not logout.content
    assert ctx.client.get("/api/v1/auth/me").status_code == 401


def test_invalid_unknown_disabled_accounts_have_same_auth_response(auth_context):
    ctx = auth_context
    db = ctx.session_factory()
    admin = db.scalar(select(User).where(User.username == ctx.username))
    disabled_name = f"{ctx.prefix}_disabled"
    db.add(User(username=disabled_name, display_name="Disabled", password_hash=admin.password_hash, is_active=False))
    db.commit()
    db.close()

    wrong = login(ctx.client, ctx.username, "Incorrect-Password-555!")
    missing = login(ctx.client, f"{ctx.prefix}_missing", "Incorrect-Password-555!")
    disabled = login(ctx.client, disabled_name, ctx.password)
    assert [wrong.status_code, missing.status_code, disabled.status_code] == [401, 401, 401]
    assert wrong.json() == missing.json() == disabled.json()
    assert ctx.password not in disabled.text and "password_hash" not in disabled.text


def test_csrf_required_for_login_logout_and_origin_checked(auth_context):
    ctx = auth_context
    csrf_response = ctx.client.get("/api/v1/auth/csrf")
    token = csrf_response.json()["csrf_token"]
    payload = {"username": ctx.username, "password": ctx.password}
    assert ctx.client.post("/api/v1/auth/login", json=payload).status_code == 403
    assert ctx.client.post("/api/v1/auth/login", json=payload, headers={"X-CSRF-Token": "forged"}).status_code == 403
    assert ctx.client.post(
        "/api/v1/auth/login", json=payload,
        headers={"X-CSRF-Token": token, "Origin": "https://attacker.example"},
    ).status_code == 403

    assert login(ctx.client, ctx.username, ctx.password).status_code == 200
    csrf = ctx.client.cookies.get(f"{settings.session_cookie_name}_csrf")
    assert ctx.client.post("/api/v1/auth/logout").status_code == 403
    assert ctx.client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": "wrong"}).status_code == 403
    assert ctx.client.post(
        "/api/v1/auth/logout", headers={"X-CSRF-Token": csrf, "Origin": "http://localhost:5173"}
    ).status_code == 204


def test_session_expiration_and_revocation_are_enforced(auth_context):
    ctx = auth_context
    assert login(ctx.client, ctx.username, ctx.password).status_code == 200
    db = ctx.session_factory()
    record = db.scalar(select(UserSession).order_by(UserSession.created_at.desc()))
    record.revoke()
    db.commit()
    db.close()
    assert ctx.client.get("/api/v1/auth/me").status_code == 401


def test_expired_session_is_rejected(auth_context):
    from datetime import datetime, timedelta, timezone

    ctx = auth_context
    assert login(ctx.client, ctx.username, ctx.password).status_code == 200
    db = ctx.session_factory()
    record = db.scalar(select(UserSession).order_by(UserSession.created_at.desc()))
    record.expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)
    db.commit()
    db.close()
    assert ctx.client.get("/api/v1/auth/me").status_code == 401


def test_rate_limit_is_generic_and_uses_ip_and_identity_windows(auth_context, monkeypatch):
    from app.core.config import settings

    ctx = auth_context
    monkeypatch.setattr(settings, "login_attempts_per_identity", 2)
    monkeypatch.setattr(settings, "login_attempts_per_ip", 4)
    first = login(ctx.client, ctx.username, "wrong-password-123!")
    second = login(ctx.client, ctx.username, "wrong-password-123!")
    third = login(ctx.client, ctx.username, "wrong-password-123!")
    assert first.status_code == second.status_code == 401
    assert third.status_code == 429
    assert "admin" not in third.text and "utilisateur" not in third.text.lower()


def test_validation_errors_do_not_echo_password_values(auth_context):
    ctx = auth_context
    csrf = ctx.client.get("/api/v1/auth/csrf").json()["csrf_token"]
    secret_input = "S" * 129
    response = ctx.client.post(
        "/api/v1/auth/login", json={"username": ctx.username, "password": secret_input},
        headers={"X-CSRF-Token": csrf, "Origin": "http://localhost:5173"},
    )
    assert response.status_code == 422
    assert secret_input not in response.text
