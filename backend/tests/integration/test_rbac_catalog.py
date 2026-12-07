from sqlalchemy import func, select

from app.models import Permission, Role
from app.services.rbac import ROLE_DEFAULTS, initialize_rbac


def test_catalog_seed_is_idempotent_and_profiles_are_least_privilege(auth_context):
    db = auth_context.session_factory()
    counts_before = (
        db.scalar(select(func.count(Role.id))),
        db.scalar(select(func.count(Permission.id))),
    )
    initialize_rbac(db)
    db.commit()
    counts_after = (
        db.scalar(select(func.count(Role.id))),
        db.scalar(select(func.count(Permission.id))),
    )
    assert counts_after == counts_before
    assert {"users.manage", "roles.manage", "sessions.manage"}.issubset(ROLE_DEFAULTS["admin"])
    assert "routers.manage" in ROLE_DEFAULTS["operator"]
    assert "users.manage" not in ROLE_DEFAULTS["operator"]
    assert "routers.manage" not in ROLE_DEFAULTS["reader"]
    db.close()
