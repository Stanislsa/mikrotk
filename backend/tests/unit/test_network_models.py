"""Tests pour les modèles réseau."""
import pytest
from datetime import datetime, timezone, timedelta

from app.models.network import NetworkAccessProfile, RadiusAccounting, UserNetworkAssignment


def test_network_access_profile_creation():
    """Test la création d'un profil d'accès réseau."""
    profile = NetworkAccessProfile(
        name="Étudiant Standard",
        description="Profil standard pour les étudiants",
        download_rate_kbps=10000,
        upload_rate_kbps=5000,
        session_timeout_minutes=480,
        daily_quota_mb=1000,
        is_active=True,
    )
    assert profile.name == "Étudiant Standard"
    assert profile.download_rate_kbps == 10000
    assert profile.is_active is True


def test_user_network_assignment_creation():
    """Test la création d'une affectation réseau."""
    from uuid import uuid4

    assignment = UserNetworkAssignment(
        user_id=uuid4(),
        network_profile_id=uuid4(),
        starts_at=datetime.now(timezone.utc),
        ends_at=datetime.now(timezone.utc) + timedelta(days=30),
        is_active=True,
    )
    assert assignment.is_active is True
    assert assignment.ends_at > assignment.starts_at


def test_user_network_assignment_validation_ends_after_starts():
    """Test la validation ends_at > starts_at."""
    from uuid import uuid4
    from app.schemas.network import UserNetworkAssignmentCreate

    now = datetime.now(timezone.utc)
    
    # Cas valide
    valid_data = UserNetworkAssignmentCreate(
        user_id=uuid4(),
        network_profile_id=uuid4(),
        starts_at=now,
        ends_at=now + timedelta(hours=1),
    )
    assert valid_data.ends_at > valid_data.starts_at

    # Cas invalide
    with pytest.raises(ValueError, match="ends_at must be after starts_at"):
        UserNetworkAssignmentCreate(
            user_id=uuid4(),
            network_profile_id=uuid4(),
            starts_at=now,
            ends_at=now - timedelta(hours=1),
        )


def test_radius_accounting_creation():
    """Test la création d'un enregistrement accounting."""
    from uuid import uuid4

    accounting = RadiusAccounting(
        radius_session_id="session_12345",
        router_id=uuid4(),
        user_id=uuid4(),
        framed_ip_address="10.0.0.100",
        calling_station_id="AA:BB:CC:DD:EE:FF",
        event_timestamp=datetime.now(timezone.utc),
        session_start_time=datetime.now(timezone.utc),
        session_stop_time=None,
        acct_session_time=0,
        input_octets=0,
        output_octets=0,
        input_gigawords=0,
        output_gigawords=0,
        terminate_cause=None,
    )
    assert accounting.radius_session_id == "session_12345"
    assert accounting.session_stop_time is None
