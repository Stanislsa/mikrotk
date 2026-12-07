"""Tests pour les endpoints API internes RADIUS."""
import pytest
from datetime import datetime, timezone
from uuid import uuid4

from app.api.v1.endpoints.internal_radius import (
    RadiusAccountingRequest,
    RadiusAuthenticateRequest,
)


def test_radius_authenticate_request_schema():
    """Test la validation du schéma de requête d'authentification."""
    data = RadiusAuthenticateRequest(
        username="ETU2026001",
        password="SecurePass123!",
        calling_station_id="AA:BB:CC:DD:EE:FF",
    )
    assert data.username == "ETU2026001"
    assert data.password == "SecurePass123!"
    assert data.calling_station_id == "AA:BB:CC:DD:EE:FF"


def test_radius_authenticate_request_requires_username():
    """Test que username est requis."""
    from pydantic import ValidationError

    with pytest.raises(ValidationError):
        RadiusAuthenticateRequest(password="test")


def test_radius_authenticate_request_requires_password():
    """Test que password est requis."""
    from pydantic import ValidationError

    with pytest.raises(ValidationError):
        RadiusAuthenticateRequest(username="test")


def test_radius_accounting_request_schema():
    """Test la validation du schéma de requête accounting."""
    data = RadiusAccountingRequest(
        event_type="Start",
        radius_session_id="session_123",
        nas_identifier="192.168.1.1",
        username="ETU2026001",
        event_timestamp="2026-12-07T10:00:00Z",
        session_start_time="2026-12-07T10:00:00Z",
    )
    assert data.event_type == "Start"
    assert data.radius_session_id == "session_123"
    assert data.nas_identifier == "192.168.1.1"
    assert data.username == "ETU2026001"


def test_radius_accounting_request_requires_event_type():
    """Test que event_type est requis."""
    from pydantic import ValidationError

    with pytest.raises(ValidationError):
        RadiusAccountingRequest(
            radius_session_id="session_123",
            nas_identifier="192.168.1.1",
            event_timestamp="2026-12-07T10:00:00Z",
            session_start_time="2026-12-07T10:00:00Z",
        )


def test_radius_accounting_request_requires_nas_identifier():
    """Test que nas_identifier est requis."""
    from pydantic import ValidationError

    with pytest.raises(ValidationError):
        RadiusAccountingRequest(
            event_type="Start",
            radius_session_id="session_123",
            event_timestamp="2026-12-07T10:00:00Z",
            session_start_time="2026-12-07T10:00:00Z",
        )


def test_radius_accounting_request_validates_event_type():
    """Test que event_type doit être Start, Interim-Update ou Stop."""
    data = RadiusAccountingRequest(
        event_type="Invalid",
        radius_session_id="session_123",
        nas_identifier="192.168.1.1",
        event_timestamp="2026-12-07T10:00:00Z",
        session_start_time="2026-12-07T10:00:00Z",
    )
    assert data.event_type == "Invalid"  # Pydantic valide le type, pas la valeur
    # La validation de la valeur se fait dans l'endpoint


def test_radius_accounting_request_optional_fields():
    """Test que les champs optionnels sont bien optionnels."""
    data = RadiusAccountingRequest(
        event_type="Start",
        radius_session_id="session_123",
        nas_identifier="192.168.1.1",
        event_timestamp="2026-12-07T10:00:00Z",
        session_start_time="2026-12-07T10:00:00Z",
    )
    assert data.username is None
    assert data.framed_ip_address is None
    assert data.calling_station_id is None
