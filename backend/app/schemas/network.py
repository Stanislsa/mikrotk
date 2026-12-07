from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field, field_validator


class NetworkAccessProfileBase(BaseModel):
    name: str = Field(..., max_length=128)
    description: str = Field(default="", max_length=255)
    download_rate_kbps: int | None = Field(None, ge=0)
    upload_rate_kbps: int | None = Field(None, ge=0)
    session_timeout_minutes: int | None = Field(None, ge=0)
    daily_quota_mb: int | None = Field(None, ge=0)
    is_active: bool = True


class NetworkAccessProfileCreate(NetworkAccessProfileBase):
    pass


class NetworkAccessProfileUpdate(BaseModel):
    name: str | None = Field(None, max_length=128)
    description: str | None = Field(None, max_length=255)
    download_rate_kbps: int | None = Field(None, ge=0)
    upload_rate_kbps: int | None = Field(None, ge=0)
    session_timeout_minutes: int | None = Field(None, ge=0)
    daily_quota_mb: int | None = Field(None, ge=0)
    is_active: bool | None = None


class NetworkAccessProfileRead(NetworkAccessProfileBase):
    id: UUID
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class UserNetworkAssignmentBase(BaseModel):
    network_profile_id: UUID
    starts_at: datetime
    ends_at: datetime | None = None
    is_active: bool = True

    @field_validator("ends_at")
    @classmethod
    def validate_ends_after_starts(cls, v: datetime | None, info) -> datetime | None:
        if v is not None and "starts_at" in info.data:
            if v <= info.data["starts_at"]:
                raise ValueError("ends_at must be after starts_at")
        return v


class UserNetworkAssignmentCreate(UserNetworkAssignmentBase):
    user_id: UUID


class UserNetworkAssignmentUpdate(BaseModel):
    network_profile_id: UUID | None = None
    starts_at: datetime | None = None
    ends_at: datetime | None = None
    is_active: bool | None = None


class UserNetworkAssignmentRead(UserNetworkAssignmentBase):
    id: UUID
    user_id: UUID
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class RadiusAccountingBase(BaseModel):
    radius_session_id: str = Field(..., max_length=64)
    nas_identifier: str = Field(..., max_length=128)  # NAS IP or identifier (immutable)
    username: str | None = Field(None, max_length=64)  # Username for lookup
    router_id: UUID | None = None
    user_id: UUID | None = None
    framed_ip_address: str | None = Field(None, max_length=45)
    calling_station_id: str | None = Field(None, max_length=64)
    event_timestamp: datetime
    session_start_time: datetime
    session_stop_time: datetime | None = None
    acct_session_time: int | None = Field(None, ge=0)
    input_octets: int | None = Field(None, ge=0)
    output_octets: int | None = Field(None, ge=0)
    input_gigawords: int | None = Field(None, ge=0)
    output_gigawords: int | None = Field(None, ge=0)
    terminate_cause: str | None = Field(None, max_length=64)


class RadiusAccountingCreate(RadiusAccountingBase):
    pass


class RadiusAccountingUpdate(BaseModel):
    session_stop_time: datetime | None = None
    acct_session_time: int | None = Field(None, ge=0)
    input_octets: int | None = Field(None, ge=0)
    output_octets: int | None = Field(None, ge=0)
    input_gigawords: int | None = Field(None, ge=0)
    output_gigawords: int | None = Field(None, ge=0)
    terminate_cause: str | None = Field(None, max_length=64)


class RadiusAccountingRead(RadiusAccountingBase):
    id: UUID
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
