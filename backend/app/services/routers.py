from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import ApiError
from app.core.logging import security_event
from app.models import Router
from app.schemas.router import RouterCreate, RouterUpdate
from app.security.secrets import (
    SecretConfigurationError, SecretDecryptionError, decrypt_password, encrypt_password,
)
from app.services.adapters.base import (
    RouterAdapter, RouterAdapterError, RouterConnectionError, RouterInterfaceNotFound,
)
from app.services.adapters.mikrotik import MikrotikAdapter
from app.services.adapters.mock import MockRouterAdapter

_mock_interface_states: dict[UUID, dict[str, bool]] = {}
_MOCK_ENABLED = {"ether1": True, "ether2": True, "bridge-local": True}


def get_adapter(router: Router) -> RouterAdapter:
    if router.is_mock:
        state = _mock_interface_states.setdefault(router.id, _MOCK_ENABLED.copy())
        return MockRouterAdapter(state)
    try:
        password = decrypt_password(router.password_encrypted)
    except SecretConfigurationError as exc:
        raise ApiError(503, "router_secret_unavailable", "La clé de chiffrement des routeurs n'est pas configurée.") from exc
    except SecretDecryptionError as exc:
        raise ApiError(503, "router_secret_unavailable", "Les identifiants de ce routeur ne peuvent pas être déchiffrés.") from exc
    return MikrotikAdapter(router.host, router.port, router.username, password)


class RouterService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_routers(self, *, search: str | None = None) -> list[Router]:
        query = select(Router).order_by(Router.name, Router.id)
        if search:
            pattern = f"%{search.strip()}%"
            query = query.where(or_(Router.name.ilike(pattern), Router.host.ilike(pattern), Router.username.ilike(pattern)))
        return list(self.db.scalars(query).all())

    def get_router(self, router_id: UUID) -> Router:
        router = self.db.get(Router, router_id)
        if router is None:
            raise ApiError(404, "router_not_found", "Routeur introuvable.")
        return router

    def create_router(self, payload: RouterCreate) -> Router:
        try:
            encrypted = encrypt_password(payload.password)
        except SecretConfigurationError as exc:
            raise ApiError(503, "router_secret_unavailable", "La clé de chiffrement des routeurs n'est pas configurée.") from exc
        router = Router(
            name=payload.name, host=payload.host, port=payload.port, username=payload.username,
            password_encrypted=encrypted, is_active=payload.is_active, is_mock=payload.is_mock,
        )
        self.db.add(router)
        try:
            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()
            raise ApiError(409, "router_name_conflict", "Un routeur porte déjà ce nom.") from exc
        self.db.refresh(router)
        security_event("router.created", str(router.id))
        return router

    def update_router(self, router_id: UUID, payload: RouterUpdate) -> Router:
        router = self.get_router(router_id)
        changes = payload.model_dump(exclude_unset=True)
        password = changes.pop("password", None)
        if password is not None:
            try:
                router.password_encrypted = encrypt_password(password)
            except SecretConfigurationError as exc:
                raise ApiError(503, "router_secret_unavailable", "La clé de chiffrement des routeurs n'est pas configurée.") from exc
        elif changes.get("is_mock") is False and router.is_mock:
            try:
                previous_password = decrypt_password(router.password_encrypted)
            except (SecretConfigurationError, SecretDecryptionError) as exc:
                raise ApiError(422, "router_password_required", "Un nouveau mot de passe est requis pour passer en mode physique.") from exc
            if not previous_password:
                raise ApiError(422, "router_password_required", "Un nouveau mot de passe est requis pour passer en mode physique.")
        for field, value in changes.items():
            setattr(router, field, value)
        if any(field in changes for field in ("host", "port", "username", "is_mock")) or password is not None:
            router.last_error = None
        router.updated_at = datetime.now(timezone.utc)
        try:
            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()
            raise ApiError(409, "router_name_conflict", "Un routeur porte déjà ce nom.") from exc
        self.db.refresh(router)
        security_event("router.updated", str(router.id))
        return router

    def delete_router(self, router_id: UUID) -> None:
        router = self.get_router(router_id)
        self.db.delete(router)
        self.db.commit()
        _mock_interface_states.pop(router_id, None)
        security_event("router.deleted", str(router_id))

    async def test_connection(self, router_id: UUID) -> dict:
        router = self.get_router(router_id)
        if not router.is_active:
            raise ApiError(409, "router_inactive", "Le routeur est désactivé.")
        adapter = get_adapter(router)
        success = False
        try:
            success = await adapter.test_connection()
        except RouterAdapterError:
            success = False
        finally:
            await adapter.close()
        router.last_connected_at = datetime.now(timezone.utc) if success else router.last_connected_at
        router.last_error = None if success else "connection_failed"
        self.db.commit()
        security_event("router.connection_test_succeeded" if success else "router.connection_test_failed", str(router.id))
        return {
            "router_id": router.id,
            "success": success,
            "is_mock": router.is_mock,
            "message": "Connexion simulée réussie." if success and router.is_mock else (
                "Connexion RouterOS réussie." if success else "Le routeur n'a pas répondu ou a refusé la connexion."
            ),
        }

    async def get_system_info(self, router_id: UUID) -> dict:
        router = self.get_router(router_id)
        adapter = get_adapter(router)
        try:
            info = await adapter.get_system_info()
        except RouterAdapterError as exc:
            router.last_error = "system_info_unavailable"
            self.db.commit()
            security_event("router.system_info_failed", str(router.id))
            raise ApiError(502, "router_unavailable", "Les informations système du routeur sont indisponibles.") from exc
        finally:
            await adapter.close()
        return {
            "router_id": router.id, "is_mock": router.is_mock, "board_name": info.board_name,
            "version": info.version, "cpu": info.cpu, "memory_bytes": info.memory_bytes,
            "free_memory_bytes": info.free_memory_bytes, "uptime_seconds": info.uptime_seconds,
        }

    async def get_interfaces(self, router_id: UUID) -> list[dict]:
        router = self.get_router(router_id)
        adapter = get_adapter(router)
        try:
            interfaces = await adapter.get_interfaces()
        except RouterAdapterError as exc:
            router.last_error = "interfaces_unavailable"
            self.db.commit()
            security_event("router.interfaces_failed", str(router.id))
            raise ApiError(502, "router_unavailable", "Les interfaces du routeur sont indisponibles.") from exc
        finally:
            await adapter.close()
        return [
            {"name": item.name, "type": item.type, "is_running": item.is_running,
             "is_enabled": item.is_enabled, "mtu": item.mtu, "mac_address": item.mac_address}
            for item in interfaces
        ]

    async def set_interface_enabled(self, router_id: UUID, name: str, enabled: bool) -> dict:
        router = self.get_router(router_id)
        if not router.is_active:
            raise ApiError(409, "router_inactive", "Le routeur est désactivé.")
        adapter = get_adapter(router)
        try:
            if enabled:
                await adapter.enable_interface(name)
            else:
                await adapter.disable_interface(name)
        except RouterInterfaceNotFound as exc:
            raise ApiError(404, "interface_not_found", "Interface introuvable sur ce routeur.") from exc
        except RouterAdapterError as exc:
            raise ApiError(502, "router_unavailable", "La modification de l'interface a échoué.") from exc
        finally:
            await adapter.close()
        security_event("router.interface_enabled" if enabled else "router.interface_disabled", str(router.id))
        return {"router_id": router.id, "name": name, "is_enabled": enabled, "is_mock": router.is_mock}
