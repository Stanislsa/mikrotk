from app.models import Base, Permission, Role, User, UserSession
from datetime import datetime, timedelta, timezone


def test_metadata_contains_identity_and_router_tables():
    assert set(Base.metadata.tables) == {
        "users", "roles", "permissions", "user_roles", "role_permissions", "user_sessions", "routers",
        "network_access_profiles", "user_network_assignments", "radius_accounting"
    }
    assert User.roles.property.secondary.name == "user_roles"
    assert Role.permissions.property.secondary.name == "role_permissions"
    assert UserSession.__table__.c.session_token_hash.unique
    assert "password_hash" not in {column.name for column in User.__table__.columns if column.name == "password"}


def test_unique_keys_foreign_keys_and_cascades_are_declared():
    assert User.__table__.c.username.unique
    assert Role.__table__.c.name.unique
    assert Permission.__table__.c.code.unique
    user_id_foreign_key = next(iter(UserSession.__table__.c.user_id.foreign_keys))
    assert user_id_foreign_key.ondelete == "CASCADE"
    index_columns = [{column.name for column in index.columns} for index in UserSession.__table__.indexes]
    assert {"user_id", "expires_at"} in index_columns
    assert {"expires_at"} in index_columns


def test_session_expiration_and_revocation():
    now = datetime.now(timezone.utc)
    record = UserSession(expires_at=now + timedelta(minutes=1))
    assert record.is_active_at(now)
    assert not record.is_active_at(now + timedelta(minutes=2))
    record.revoke(now)
    assert not record.is_active_at(now)
    assert record.revoked_at == now
