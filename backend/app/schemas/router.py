from __future__ import annotations

import ipaddress
import re
from datetime import datetime
from uuid import UUID

from pydantic import Field, field_validator, model_validator

from app.schemas.common import ApiModel


def _normalise_host(value: str) -> str:
    host = value.strip().rstrip(".")
    if not host or len(host) > 255 or any(char in host for char in "/:@?#[]\\"):
        raise ValueError("L’hôte doit être une adresse IP ou un nom DNS valide.")
    try:
        return str(ipaddress.ip_address(host))
    except ValueError:
        try:
            ascii_host = host.encode("idna").decode("ascii").lower()
        except UnicodeError as exc:
            raise ValueError("Le nom DNS est invalide.") from exc
        labels = ascii_host.split(".")
        if any(not label or len(label) > 63 or not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]*[a-z0-9])?", label) for label in labels):
            raise ValueError("Le nom DNS est invalide.")
        return ascii_host


class RouterCreate(ApiModel):
    name: str = Field(min_length=1, max_length=128)
    host: str = Field(min_length=1, max_length=255)
    port: int = Field(default=8728, ge=1, le=65535)
    username: str = Field(min_length=1, max_length=64)
    password: str = Field(default="", max_length=128)
    is_active: bool = True
    is_mock: bool = False

    @field_validator("name", "username")
    @classmethod
    def strip_required_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Cette valeur est obligatoire.")
        return value

    @field_validator("host")
    @classmethod
    def validate_host(cls, value: str) -> str:
        return _normalise_host(value)

    @model_validator(mode="after")
    def require_physical_password(self) -> "RouterCreate":
        if not self.is_mock and not self.password:
            raise ValueError("Le mot de passe est obligatoire pour un routeur physique.")
        if not self.is_mock and not self.password.isascii():
            raise ValueError("RouterOS API accepte uniquement les mots de passe ASCII.")
        return self


class RouterUpdate(ApiModel):
    name: str | None = Field(default=None, min_length=1, max_length=128)
    host: str | None = Field(default=None, min_length=1, max_length=255)
    port: int | None = Field(default=None, ge=1, le=65535)
    username: str | None = Field(default=None, min_length=1, max_length=64)
    password: str | None = Field(default=None, min_length=1, max_length=128)
    is_active: bool | None = None
    is_mock: bool | None = None

    @field_validator("name", "username")
    @classmethod
    def strip_optional_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        if not value:
            raise ValueError("Cette valeur ne peut pas être vide.")
        return value

    @field_validator("host")
    @classmethod
    def validate_optional_host(cls, value: str | None) -> str | None:
        return _normalise_host(value) if value is not None else None

    @model_validator(mode="after")
    def require_changes(self) -> "RouterUpdate":
        if not self.model_fields_set:
            raise ValueError("Au moins un champ doit être fourni.")
        if self.password is not None and not self.password.isascii():
            raise ValueError("RouterOS API accepte uniquement les mots de passe ASCII.")
        return self


class RouterRead(ApiModel):
    id: UUID
    name: str
    host: str
    port: int
    username: str
    is_active: bool
    is_mock: bool
    last_connected_at: datetime | None
    last_error: str | None
    created_at: datetime
    updated_at: datetime


class RouterConnectionResult(ApiModel):
    router_id: UUID
    success: bool
    is_mock: bool
    message: str


class RouterSystemInfo(ApiModel):
    router_id: UUID
    is_mock: bool
    board_name: str
    version: str
    cpu: str
    memory_bytes: int | None
    free_memory_bytes: int | None
    uptime_seconds: int | None


class InterfaceRead(ApiModel):
    name: str
    type: str
    is_running: bool
    is_enabled: bool
    mtu: int | None
    mac_address: str | None


class InterfaceActionResult(ApiModel):
    router_id: UUID
    name: str
    is_enabled: bool
    is_mock: bool
