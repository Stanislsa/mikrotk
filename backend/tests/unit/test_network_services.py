"""Tests pour les services réseau."""
import pytest
from datetime import datetime, timezone, timedelta
from uuid import uuid4

from app.models import NetworkAccessProfile, RadiusAccounting, UserNetworkAssignment
from app.schemas.network import (
    NetworkAccessProfileCreate,
    RadiusAccountingCreate,
    UserNetworkAssignmentCreate,
)
from app.services.network import (
    NetworkAssignmentService,
    NetworkProfileService,
    RadiusAccountingService,
    RadiusAuthenticationService,
)


def test_network_profile_service_exists():
    """Test que le service de profil réseau existe."""
    assert NetworkProfileService is not None
    assert hasattr(NetworkProfileService, "create_profile")
    assert hasattr(NetworkProfileService, "get_profile")
    assert hasattr(NetworkProfileService, "list_profiles")


def test_network_assignment_service_exists():
    """Test que le service d'affectation réseau existe."""
    assert NetworkAssignmentService is not None
    assert hasattr(NetworkAssignmentService, "create_assignment")
    assert hasattr(NetworkAssignmentService, "get_active_assignment")


def test_radius_accounting_service_exists():
    """Test que le service accounting RADIUS existe."""
    assert RadiusAccountingService is not None
    assert hasattr(RadiusAccountingService, "process_accounting_event")


def test_radius_authentication_service_exists():
    """Test que le service d'authentification RADIUS existe."""
    assert RadiusAuthenticationService is not None
    assert hasattr(RadiusAuthenticationService, "authenticate_user")


def test_network_profile_schema_validation():
    """Test la validation des schémas de profil réseau."""
    profile = NetworkAccessProfileCreate(
        name="Test Profile",
        description="Test description",
        download_rate_kbps=10000,
        upload_rate_kbps=5000,
    )
    assert profile.name == "Test Profile"
    assert profile.download_rate_kbps == 10000


def test_user_network_assignment_schema_validation():
    """Test la validation des schémas d'affectation réseau."""
    now = datetime.now(timezone.utc)
    assignment = UserNetworkAssignmentCreate(
        user_id=uuid4(),
        network_profile_id=uuid4(),
        starts_at=now,
        ends_at=now + timedelta(hours=1),
    )
    assert assignment.ends_at > assignment.starts_at


def test_radius_accounting_schema_validation():
    """Test la validation des schémas accounting RADIUS."""
    accounting = RadiusAccountingCreate(
        radius_session_id="session_123",
        nas_identifier="192.168.1.1",
        event_timestamp=datetime.now(timezone.utc),
        session_start_time=datetime.now(timezone.utc),
        session_stop_time=None,
        acct_session_time=0,
        input_octets=0,
        output_octets=0,
    )
    assert accounting.radius_session_id == "session_123"
    assert accounting.nas_identifier == "192.168.1.1"
    assert accounting.session_stop_time is None


def test_radius_accounting_schema_requires_nas_identifier():
    """Test que nas_identifier est requis dans le schema."""
    from pydantic import ValidationError

    with pytest.raises(ValidationError):
        RadiusAccountingCreate(
            radius_session_id="session_123",
            event_timestamp=datetime.now(timezone.utc),
            session_start_time=datetime.now(timezone.utc),
        )
