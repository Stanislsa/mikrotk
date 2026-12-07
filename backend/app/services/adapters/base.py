from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass


class RouterAdapterError(Exception):
    """Erreur RouterOS sans détail sensible du transport."""


class RouterConnectionError(RouterAdapterError):
    """Le routeur ne peut pas être joint ou authentifié."""


class RouterInterfaceNotFound(RouterAdapterError):
    """L'interface demandée n'existe pas sur le routeur."""


@dataclass(frozen=True)
class RouterSystemInfo:
    board_name: str
    version: str
    cpu: str
    memory_bytes: int | None
    free_memory_bytes: int | None
    uptime_seconds: int | None


@dataclass(frozen=True)
class InterfaceInfo:
    name: str
    type: str
    is_running: bool
    is_enabled: bool
    mtu: int | None
    mac_address: str | None


class RouterAdapter(ABC):
    @abstractmethod
    async def test_connection(self) -> bool: ...

    @abstractmethod
    async def get_system_info(self) -> RouterSystemInfo: ...

    @abstractmethod
    async def get_interfaces(self) -> list[InterfaceInfo]: ...

    @abstractmethod
    async def enable_interface(self, name: str) -> bool: ...

    @abstractmethod
    async def disable_interface(self, name: str) -> bool: ...

    @abstractmethod
    async def close(self) -> None: ...
