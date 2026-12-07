from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID, uuid4

from sqlalchemy import BigInteger, Boolean, CheckConstraint, DateTime, ForeignKey, Index, Integer, String, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base
from app.models.user import utc_now


class NetworkAccessProfile(Base):
    __tablename__ = "network_access_profiles"
    __table_args__ = (
        Index("ix_network_access_profiles_is_active", "is_active"),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    name: Mapped[str] = mapped_column(String(128), nullable=False, unique=True)
    description: Mapped[str] = mapped_column(String(255), nullable=False, default="", server_default="")
    download_rate_kbps: Mapped[int | None] = mapped_column(Integer, nullable=True)
    upload_rate_kbps: Mapped[int | None] = mapped_column(Integer, nullable=True)
    session_timeout_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    daily_quota_mb: Mapped[int | None] = mapped_column(Integer, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="true")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now, server_default=func.now())


class UserNetworkAssignment(Base):
    __tablename__ = "user_network_assignments"
    __table_args__ = (
        CheckConstraint("ends_at IS NULL OR ends_at > starts_at", name="chk_user_network_assignments_ends_at"),
        Index("ix_user_network_assignments_user_id", "user_id"),
        Index("ix_user_network_assignments_is_active", "is_active"),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    network_profile_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("network_access_profiles.id", ondelete="RESTRICT"), nullable=False
    )
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    ends_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="true")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now, server_default=func.now())

    network_profile: Mapped["NetworkAccessProfile"] = relationship()


class RadiusAccounting(Base):
    __tablename__ = "radius_accounting"
    __table_args__ = (
        Index("ix_radius_accounting_user_id", "user_id"),
        Index("ix_radius_accounting_router_id", "router_id"),
        Index("ix_radius_accounting_session_start_time", "session_start_time"),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    radius_session_id: Mapped[str] = mapped_column(String(64), nullable=False)
    nas_identifier: Mapped[str] = mapped_column(String(128), nullable=False)  # NAS IP or identifier (immutable)
    username: Mapped[str | None] = mapped_column(String(64), nullable=True)  # Username for lookup
    router_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("routers.id", ondelete="SET NULL"), nullable=True
    )
    user_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    framed_ip_address: Mapped[str | None] = mapped_column(String(45), nullable=True)  # IPv4 or IPv6
    calling_station_id: Mapped[str | None] = mapped_column(String(64), nullable=True)  # MAC address
    event_timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    session_start_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    session_stop_time: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    acct_session_time: Mapped[int | None] = mapped_column(Integer, nullable=True)  # seconds
    input_octets: Mapped[int | None] = mapped_column(BigInteger, nullable=True)  # Use BIGINT for RADIUS volumes
    output_octets: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    input_gigawords: Mapped[int | None] = mapped_column(Integer, nullable=True)
    output_gigawords: Mapped[int | None] = mapped_column(Integer, nullable=True)
    terminate_cause: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now, server_default=func.now())
