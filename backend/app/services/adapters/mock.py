from __future__ import annotations

from app.services.adapters.base import (
    InterfaceInfo, RouterAdapter, RouterInterfaceNotFound, RouterSystemInfo,
)


class MockRouterAdapter(RouterAdapter):
    """Adaptateur déterministe de démonstration/test, toujours marqué simulé."""

    _interfaces = (
        InterfaceInfo("ether1", "ether", True, True, 1500, "02:00:00:00:00:01"),
        InterfaceInfo("ether2", "ether", False, True, 1500, "02:00:00:00:00:02"),
        InterfaceInfo("bridge-local", "bridge", True, True, 1500, "02:00:00:00:00:03"),
    )

    def __init__(self, state: dict[str, bool] | None = None) -> None:
        self._enabled = state if state is not None else {item.name: item.is_enabled for item in self._interfaces}

    async def test_connection(self) -> bool:
        return True

    async def get_system_info(self) -> RouterSystemInfo:
        return RouterSystemInfo(
            board_name="Routeur de simulation",
            version="SIMULÉ",
            cpu="SIMULÉ",
            memory_bytes=None,
            free_memory_bytes=None,
            uptime_seconds=None,
        )

    async def get_interfaces(self) -> list[InterfaceInfo]:
        return [
            InterfaceInfo(
                name=item.name,
                type=item.type,
                is_running=item.is_running and self._enabled.get(item.name, item.is_enabled),
                is_enabled=self._enabled.get(item.name, item.is_enabled),
                mtu=item.mtu,
                mac_address=item.mac_address,
            )
            for item in self._interfaces
        ]

    async def enable_interface(self, name: str) -> bool:
        if name not in self._enabled:
            raise RouterInterfaceNotFound("Interface simulée introuvable.")
        self._enabled[name] = True
        return True

    async def disable_interface(self, name: str) -> bool:
        if name not in self._enabled:
            raise RouterInterfaceNotFound("Interface simulée introuvable.")
        self._enabled[name] = False
        return True

    async def close(self) -> None:
        return None
