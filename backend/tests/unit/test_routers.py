import asyncio
from uuid import uuid4

import pytest
from cryptography.fernet import Fernet
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.core.config import settings
from app.models import Base, Router
from app.schemas.router import RouterCreate, RouterUpdate
from app.security.secrets import SecretDecryptionError, decrypt_password, encrypt_password
from app.services.adapters.base import RouterInterfaceNotFound
from app.services.adapters.mock import MockRouterAdapter
from app.services.adapters import mikrotik
from app.services.routers import RouterService


@pytest.fixture
def database():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        yield session
    engine.dispose()


@pytest.fixture
def encryption_key(monkeypatch):
    from pydantic import SecretStr

    monkeypatch.setattr(settings, "fernet_key", SecretStr(Fernet.generate_key().decode("ascii")))


def test_router_secrets_encrypt_and_reject_tampering(encryption_key):
    ciphertext = encrypt_password("router-password")
    assert ciphertext != "router-password"
    assert decrypt_password(ciphertext) == "router-password"
    with pytest.raises(SecretDecryptionError):
        decrypt_password(ciphertext[:-2] + "xx")


def test_router_payload_validates_host_and_physical_password():
    payload = RouterCreate(name=" Core ", host="EXAMPLE.COM.", username=" admin ", password="ascii123")
    assert payload.name == "Core"
    assert payload.host == "example.com"
    with pytest.raises(ValueError, match="ASCII"):
        RouterCreate(name="Core", host="192.0.2.1", username="admin", password="motdepasse-é")
    with pytest.raises(ValueError, match="obligatoire"):
        RouterCreate(name="Core", host="192.0.2.1", username="admin")


def test_mock_adapter_is_explicit_and_interface_state_is_local():
    async def exercise():
        state = {"ether1": True, "ether2": True, "bridge-local": True}
        adapter = MockRouterAdapter(state)
        info = await adapter.get_system_info()
        assert info.version == "SIMULÉ"
        assert info.memory_bytes is None and info.uptime_seconds is None
        await adapter.disable_interface("ether1")
        assert next(i for i in await adapter.get_interfaces() if i.name == "ether1").is_enabled is False
        with pytest.raises(RouterInterfaceNotFound):
            await adapter.disable_interface("unknown")
        await adapter.close()
    asyncio.run(exercise())


def test_mikrotik_adapter_uses_client_contract_without_network(monkeypatch):
    class FakePath:
        def __init__(self, rows, api):
            self.rows = rows
            self.api = api

        def __iter__(self):
            return iter(self.rows)

        def select(self, *fields):
            return [{key: row[key] for key in fields if key in row} for row in self.rows]

        def update(self, **values):
            self.api.updates.append(values)

    class FakeApi:
        def __init__(self):
            self.updates = []
            self.closed = False
            self.interface_rows = [
                {".id": "*1", "name": "ether1", "type": "ether", "running": "true",
                 "disabled": "false", "mtu": "1500", "mac-address": "02:00:00:00:00:01"}
            ]

        def path(self, *parts):
            if parts == ("system", "resource"):
                return [{"board-name": "hAP test", "version": "7.15", "cpu": "ARM",
                         "total-memory": "1024", "free-memory": "512", "uptime": "2w3d4h5m6s"}]
            if parts == ("system", "routerboard"):
                return [{"model": "hAP ax test"}]
            return FakePath(self.interface_rows, self)

        def close(self):
            self.closed = True

    captured = {}
    api = FakeApi()
    tls_calls = []

    class FakeTlsContext:
        def wrap_socket(self, sock, *, server_hostname):
            tls_calls.append((sock, server_hostname))
            return "tls-wrapped-socket"

    def fake_connect(**kwargs):
        captured.update(kwargs)
        return api

    monkeypatch.setattr(mikrotik, "connect", fake_connect)
    monkeypatch.setattr(mikrotik.ssl, "create_default_context", FakeTlsContext)

    async def exercise():
        adapter = mikrotik.MikrotikAdapter("router.example.test", 8729, "admin", "password")
        info = await adapter.get_system_info()
        assert info.board_name == "hAP ax test"
        assert info.memory_bytes == 1024 and info.free_memory_bytes == 512
        assert info.uptime_seconds == 17 * 86400 + 4 * 3600 + 5 * 60 + 6
        interfaces = await adapter.get_interfaces()
        assert interfaces[0].name == "ether1" and interfaces[0].is_running
        await adapter.disable_interface("ether1")
        await adapter.enable_interface("ether1")
        await adapter.close()

    asyncio.run(exercise())
    assert captured["timeout"] == 5.0 and captured["encoding"] == "UTF-8"
    assert captured["ssl_wrapper"] is not None
    assert captured["ssl_wrapper"]("socket") == "tls-wrapped-socket"
    assert tls_calls == [("socket", "router.example.test")]
    assert api.updates == [
        {".id": "*1", "disabled": True},
        {".id": "*1", "disabled": False},
    ]
    assert api.closed


def test_router_service_crud_never_returns_encrypted_password(database, encryption_key):
    service = RouterService(database)
    router = service.create_router(RouterCreate(
        name="Lab Router", host="192.0.2.10", username="admin", password="router-password",
    ))
    assert router.password_encrypted != "router-password"
    assert service.list_routers(search="lab")[0].id == router.id
    updated = service.update_router(router.id, RouterUpdate(name="Lab Router 2"))
    assert updated.name == "Lab Router 2"
    assert service.get_router(router.id).password_encrypted == router.password_encrypted
    service.delete_router(router.id)
    assert service.list_routers() == []


def test_router_response_schema_excludes_secrets():
    from datetime import datetime, timezone

    router = Router(
        id=uuid4(), name="safe", host="192.0.2.1", port=8728, username="operator",
        password_encrypted="ciphertext-must-never-leak", is_active=True, is_mock=False,
        last_connected_at=None, last_error=None, created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )
    response = __import__("app.schemas.router", fromlist=["RouterRead"]).RouterRead.model_validate(router)
    assert "password" not in response.model_dump()
    assert "ciphertext-must-never-leak" not in response.model_dump_json()
