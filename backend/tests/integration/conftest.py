from dataclasses import dataclass
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.core.database import get_db
from app.main import app
from app.models import Permission, Role, User
from app.security.passwords import hash_password
from app.security.rate_limit import login_rate_limiter
from app.services.rbac import initialize_rbac


@dataclass
class AuthContext:
    client: TestClient
    session_factory: object
    engine: object
    prefix: str
    username: str
    password: str


@pytest.fixture
def auth_context(postgres_test_url):
    configured_target = make_url(postgres_test_url)
    assert configured_target.database == "mikrotik_manager_test"
    engine = create_engine(postgres_test_url, pool_pre_ping=True, connect_args={"connect_timeout": 3})
    actual_db = engine.connect()
    try:
        assert actual_db.scalar(text("select current_database()")) == "mikrotik_manager_test"
        assert actual_db.scalar(text("select version_num from alembic_version")) == "0001_identity"
    finally:
        actual_db.close()

    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    prefix = f"p2b2_{uuid4().hex[:12]}"
    username, password = f"{prefix}_admin", "This-Is-A-Test-Password-7!"
    db = factory()
    initialize_rbac(db)
    admin_role = db.scalar(select(Role).where(Role.name == "admin"))
    db.add(User(username=username, display_name="Test Administrator",
                password_hash=hash_password(password), roles=[admin_role], is_active=True))
    db.commit()
    db.close()

    def override_get_db():
        session = factory()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    login_rate_limiter.reset()
    client = TestClient(app)
    ctx = AuthContext(client, factory, engine, prefix, username, password)
    try:
        yield ctx
    finally:
        client.close()
        app.dependency_overrides.pop(get_db, None)
        cleanup = factory()
        cleanup.query(User).filter(User.username.like(f"{prefix}%")).delete(synchronize_session=False)
        cleanup.commit()
        cleanup.close()
        engine.dispose()
        login_rate_limiter.reset()


def login(client: TestClient, username: str, password: str):
    csrf = client.get("/api/v1/auth/csrf").json()["csrf_token"]
    return client.post(
        "/api/v1/auth/login", json={"username": username, "password": password},
        headers={"X-CSRF-Token": csrf, "Origin": "http://localhost:5173"},
    )
