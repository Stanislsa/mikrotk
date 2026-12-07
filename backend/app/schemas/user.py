from datetime import datetime
from uuid import UUID

from pydantic import ConfigDict, Field

from app.schemas.common import ApiModel


class UserCreate(ApiModel):
    username: str = Field(min_length=3, max_length=64, pattern=r"^[a-zA-Z0-9_.-]+$")
    display_name: str = Field(min_length=1, max_length=128)
    password: str = Field(min_length=12, max_length=128)


class UserRead(ApiModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    username: str
    display_name: str
    is_active: bool
    created_at: datetime
    updated_at: datetime
    last_login_at: datetime | None
    role_names: list[str] = Field(default_factory=list)


class LoginRequest(ApiModel):
    username: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=128)


class UserCreateRequest(ApiModel):
    username: str = Field(min_length=3, max_length=64, pattern=r"^[a-zA-Z0-9_.-]+$")
    display_name: str = Field(min_length=1, max_length=128)
    password: str = Field(min_length=12, max_length=128)
    role_ids: list[UUID] = Field(default_factory=list, max_length=20)


class UserPatchRequest(ApiModel):
    display_name: str | None = Field(default=None, min_length=1, max_length=128)
    is_active: bool | None = None
    password: str | None = Field(default=None, min_length=12, max_length=128)
    role_ids: list[UUID] | None = Field(default=None, max_length=20)


class IdentityRead(ApiModel):
    id: UUID
    username: str
    display_name: str
    is_active: bool
    roles: list[str]
    permissions: list[str]


class LoginResponse(ApiModel):
    user: IdentityRead
    csrf_token: str


class RoleRead(ApiModel):
    id: UUID
    name: str
    description: str


class PermissionRead(ApiModel):
    id: UUID
    code: str
    description: str
