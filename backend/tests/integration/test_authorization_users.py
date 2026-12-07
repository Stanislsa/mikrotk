from fastapi.testclient import TestClient

from sqlalchemy import select

from app.core.config import settings
from app.models import Permission, Role, User
from app.security.passwords import hash_password

from .conftest import login


def _csrf_headers(client, token=None):
    token = token or client.cookies.get(f"{settings.session_cookie_name}_csrf")
    return {"X-CSRF-Token": token, "Origin": "http://localhost:5173"}


def test_rbac_user_crud_and_deactivation_revokes_sessions(auth_context):
    ctx = auth_context
    assert ctx.client.get("/api/v1/users").status_code == 401
    assert login(ctx.client, ctx.username, ctx.password).status_code == 200
    assert ctx.client.get("/api/v1/users").status_code == 200
    assert ctx.client.get("/api/v1/roles").status_code == 200
    assert ctx.client.get("/api/v1/permissions").status_code == 200

    db = ctx.session_factory()
    reader = db.scalar(select(Role).where(Role.name == "reader"))
    db.close()
    target_name = f"{ctx.prefix}_reader"
    payload = {"username": target_name, "display_name": "Initial Reader", "password": "Reader-Password-777!", "role_ids": [str(reader.id)]}
    created = ctx.client.post("/api/v1/users", json=payload, headers=_csrf_headers(ctx.client))
    assert created.status_code == 201
    target_id = created.json()["id"]
    assert "password_hash" not in created.text and "Reader-Password-777!" not in created.text
    assert created.json()["role_names"] == ["reader"]
    assert ctx.client.post("/api/v1/users", json=payload, headers=_csrf_headers(ctx.client)).status_code == 409
    assert ctx.client.get(f"/api/v1/users/{target_id}").status_code == 200
    assert ctx.client.patch(f"/api/v1/users/{target_id}", json={"display_name": "Updated Reader"},
                            headers=_csrf_headers(ctx.client)).json()["display_name"] == "Updated Reader"

    reader_client = TestClient(ctx.client.app)
    assert login(reader_client, target_name, "Reader-Password-777!").status_code == 200
    assert reader_client.get("/api/v1/auth/me").status_code == 200
    assert reader_client.get("/api/v1/users").status_code == 403
    changed_password = "Updated-Reader-Password-777!"
    assert ctx.client.patch(
        f"/api/v1/users/{target_id}", json={"password": changed_password},
        headers=_csrf_headers(ctx.client),
    ).status_code == 200
    assert reader_client.get("/api/v1/auth/me").status_code == 401
    assert login(reader_client, target_name, "Reader-Password-777!").status_code == 401
    assert login(reader_client, target_name, changed_password).status_code == 200
    sessions = reader_client.get("/api/v1/auth/sessions").json()
    assert len(sessions) == 2
    assert sum(session["revoked_at"] is None for session in sessions) == 1
    assert sum(session["is_current"] for session in sessions) == 1

    assert ctx.client.patch(f"/api/v1/users/{target_id}", json={"is_active": False},
                            headers=_csrf_headers(ctx.client)).status_code == 200
    assert reader_client.get("/api/v1/auth/me").status_code == 401
    assert login(reader_client, target_name, "Reader-Password-777!").status_code == 401
    reader_client.close()


def test_last_admin_protected_and_manager_cannot_promote_self(auth_context):
    ctx = auth_context
    assert login(ctx.client, ctx.username, ctx.password).status_code == 200
    admin = ctx.client.get("/api/v1/auth/me").json()
    assert ctx.client.patch(f"/api/v1/users/{admin['id']}", json={"is_active": False},
                            headers=_csrf_headers(ctx.client)).status_code == 409
    assert ctx.client.delete(f"/api/v1/users/{admin['id']}", headers=_csrf_headers(ctx.client)).status_code == 409

    db = ctx.session_factory()
    manage = db.scalar(select(Permission).where(Permission.code == "users.manage"))
    manager_role = Role(name=f"{ctx.prefix}_manager", description="test role", permissions=[manage])
    manager_name = f"{ctx.prefix}_manager"
    manager = User(username=manager_name, display_name="Manager",
                   password_hash=hash_password("Manager-Password-777!"),
                   roles=[manager_role], is_active=True)
    admin_role = db.scalar(select(Role).where(Role.name == "admin"))
    admin_role_id = admin_role.id
    db.add_all([manager_role, manager])
    db.commit()
    manager_id, manager_password = manager.id, "Manager-Password-777!"
    db.close()

    manager_client = TestClient(ctx.client.app)
    assert login(manager_client, manager_name, manager_password).status_code == 200
    response = manager_client.patch(
        f"/api/v1/users/{manager_id}", json={"role_ids": [str(admin_role_id)]},
        headers=_csrf_headers(manager_client),
    )
    assert response.status_code == 403
    manager_client.close()


def test_session_owner_and_admin_revocation_rules(auth_context):
    ctx = auth_context
    assert login(ctx.client, ctx.username, ctx.password).status_code == 200
    own = ctx.client.get("/api/v1/auth/sessions").json()[0]
    assert ctx.client.delete(f"/api/v1/auth/sessions/{own['id']}", headers=_csrf_headers(ctx.client)).status_code == 204
    assert ctx.client.get("/api/v1/auth/me").status_code == 401


def test_admin_can_revoke_another_accounts_session(auth_context):
    ctx = auth_context
    assert login(ctx.client, ctx.username, ctx.password).status_code == 200
    db = ctx.session_factory()
    reader_role = db.scalar(select(Role).where(Role.name == "reader"))
    username, password = f"{ctx.prefix}_other", "Other-Reader-Password-7!"
    other = User(username=username, display_name="Other", password_hash=hash_password(password), roles=[reader_role])
    db.add(other)
    db.commit()
    user_id = other.id
    db.close()

    other_client = TestClient(ctx.client.app)
    assert login(other_client, username, password).status_code == 200
    session_id = other_client.get("/api/v1/auth/sessions").json()[0]["id"]
    response = ctx.client.delete(f"/api/v1/auth/sessions/{session_id}", headers=_csrf_headers(ctx.client))
    assert response.status_code == 204
    assert other_client.get("/api/v1/auth/me").status_code == 401
    other_client.close()
