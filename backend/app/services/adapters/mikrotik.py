from __future__ import annotations

import asyncio
import re
import ssl
from collections.abc import Callable
from typing import Any, TypeVar

from librouteros import connect

from app.services.adapters.base import (
    InterfaceInfo, RouterAdapter, RouterAdapterError, RouterConnectionError,
    RouterInterfaceNotFound, RouterSystemInfo,
)

T = TypeVar("T")


def _as_text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace")
    return str(value)


def _as_int(value: Any) -> int | None:
    try:
        return int(value) if value not in (None, "") else None
    except (TypeError, ValueError):
        return None


def _as_bool(value: Any) -> bool:
    return value is True or _as_text(value).strip().lower() in {"true", "yes", "1"}


def _uptime_seconds(value: Any) -> int | None:
    text = _as_text(value).strip().lower()
    if not text:
        return None
    parts = {unit: int(amount) for amount, unit in re.findall(r"(\d+)(w|d|h|m|s)", text)}
    if parts:
        return parts.get("w", 0) * 604800 + parts.get("d", 0) * 86400 + parts.get("h", 0) * 3600 + parts.get("m", 0) * 60 + parts.get("s", 0)
    if re.fullmatch(r"\d+:\d{2}:\d{2}", text):
        hours, minutes, seconds = (int(part) for part in text.split(":"))
        return hours * 3600 + minutes * 60 + seconds
    if re.fullmatch(r"\d+:\d{2}:\d{2}:\d{2}", text):
        days, hours, minutes, seconds = (int(part) for part in text.split(":"))
        return days * 86400 + hours * 3600 + minutes * 60 + seconds
    return None


class MikrotikAdapter(RouterAdapter):
    """Client librouteros synchrone isolé dans un worker thread."""

    def __init__(self, host: str, port: int, username: str, password: str, timeout: float = 5.0) -> None:
        self.host = host
        self.port = port
        self.username = username
        self.password = password
        self.timeout = timeout
        self._api = None
        self._lock = asyncio.Lock()

    def _ensure_connected(self) -> None:
        if self._api is None:
            try:
                options = dict(
                    host=self.host,
                    port=self.port,
                    username=self.username,
                    password=self.password,
                    timeout=self.timeout,
                    encoding="UTF-8",
                )
                if self.port == 8729:
                    tls_context = ssl.create_default_context()
                    options["ssl_wrapper"] = lambda sock: tls_context.wrap_socket(
                        sock, server_hostname=self.host
                    )
                self._api = connect(**options)
            except Exception as exc:
                raise RouterConnectionError("Connexion RouterOS impossible.") from None

    def _execute(self, operation: Callable[[Any], T]) -> T:
        self._ensure_connected()
        try:
            return operation(self._api)
        except RouterAdapterError:
            raise
        except Exception:
            raise RouterAdapterError("Opération RouterOS impossible.") from None

    async def _run(self, operation: Callable[[Any], T]) -> T:
        async with self._lock:
            try:
                return await asyncio.to_thread(self._execute, operation)
            except RouterAdapterError:
                raise
            except Exception:
                raise RouterAdapterError("Opération RouterOS impossible.") from None

    async def test_connection(self) -> bool:
        try:
            rows = await self._run(lambda api: tuple(api.path("system", "resource")))
            return bool(rows)
        except RouterConnectionError:
            return False

    async def get_system_info(self) -> RouterSystemInfo:
        def read(api: Any) -> RouterSystemInfo:
            resources = tuple(api.path("system", "resource"))
            if not resources:
                raise RouterAdapterError("Informations système indisponibles.")
            resource = resources[0]
            boards = tuple(api.path("system", "routerboard"))
            board = boards[0] if boards else {}
            return RouterSystemInfo(
                board_name=_as_text(board.get("model") or resource.get("board-name")),
                version=_as_text(resource.get("version")),
                cpu=_as_text(resource.get("cpu")),
                memory_bytes=_as_int(resource.get("total-memory")),
                free_memory_bytes=_as_int(resource.get("free-memory")),
                uptime_seconds=_uptime_seconds(resource.get("uptime")),
            )
        return await self._run(read)

    async def get_interfaces(self) -> list[InterfaceInfo]:
        def read(api: Any) -> list[InterfaceInfo]:
            interfaces = []
            for row in api.path("interface"):
                interfaces.append(InterfaceInfo(
                    name=_as_text(row.get("name")),
                    type=_as_text(row.get("type")),
                    is_running=_as_bool(row.get("running")),
                    is_enabled=not _as_bool(row.get("disabled")),
                    mtu=_as_int(row.get("mtu")),
                    mac_address=_as_text(row.get("mac-address")) or None,
                ))
            return interfaces
        return await self._run(read)

    async def _set_interface(self, name: str, enabled: bool) -> bool:
        def update(api: Any) -> bool:
            path = api.path("interface")
            matches = [row for row in path.select(".id", "name") if _as_text(row.get("name")) == name]
            if not matches:
                raise RouterInterfaceNotFound("Interface RouterOS introuvable.")
            path.update(**{".id": matches[0][".id"], "disabled": not enabled})
            return True
        return await self._run(update)

    async def enable_interface(self, name: str) -> bool:
        return await self._set_interface(name, True)

    async def disable_interface(self, name: str) -> bool:
        return await self._set_interface(name, False)

    def _close_sync(self) -> None:
        api, self._api = self._api, None
        if api is not None:
            try:
                api.close()
            except Exception:
                pass

    async def close(self) -> None:
        async with self._lock:
            try:
                await asyncio.to_thread(self._close_sync)
            except Exception:
                self._api = None

    async def __aenter__(self) -> "MikrotikAdapter":
        return self

    async def __aexit__(self, *_: object) -> None:
        await self.close()
