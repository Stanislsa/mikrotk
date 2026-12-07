from __future__ import annotations

import logging
import secrets
from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, Request, Response, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.logging import security_event
from app.core.rate_limit import check_radius_rate_limit
from app.schemas.network import RadiusAccountingCreate
from app.services.network import RadiusAccountingService, RadiusAuthenticationService

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/internal/radius", tags=["Internal RADIUS"])


class RadiusAuthenticateRequest(BaseModel):
    """Schéma de requête pour l'authentification RADIUS."""
    username: str
    password: str
    calling_station_id: str | None = None


class RadiusAccountingRequest(BaseModel):
    """Schéma de requête pour l'Accounting RADIUS."""
    event_type: str
    radius_session_id: str
    nas_identifier: str
    username: str | None = None
    nas_ip_address: str | None = None
    framed_ip_address: str | None = None
    calling_station_id: str | None = None
    event_timestamp: str
    session_start_time: str
    session_stop_time: str | None = None
    acct_session_time: int | None = None
    input_octets: int | None = None
    output_octets: int | None = None
    input_gigawords: int | None = None
    output_gigawords: int | None = None
    terminate_cause: str | None = None


def verify_internal_api_key(
    x_internal_api_key: Annotated[str | None, Header()] = None,
    request: Request = None,
) -> tuple[str, str]:
    """Vérifie l'API key et l'IP du routeur pour les endpoints internes RADIUS."""
    if x_internal_api_key is None:
        security_event("internal_radius_missing_api_key")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="API key manquante",
        )

    # Vérification de l'API key (stockée dans INTERNAL_API_KEY)
    expected_key = getattr(settings, "internal_api_key", None)
    if expected_key is None:
        logger.error("INTERNAL_API_KEY non configurée")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Configuration serveur incorrecte",
        )

    # Comparaison sécurisée pour éviter les attaques par timing
    if not secrets.compare_digest(x_internal_api_key, expected_key):
        security_event("internal_radius_invalid_api_key")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="API key invalide",
        )

    # Récupération de l'IP réelle depuis la connexion TCP (non falsifiable)
    # Note: Cette IP est celle de FreeRADIUS, pas du MikroTik
    client_ip = request.client.host if request.client else "unknown"

    # Vérification de l'IP whitelist (stockée dans ALLOWED_ROUTER_IPS)
    allowed_ips = getattr(settings, "allowed_router_ips", "").split(",")
    if client_ip not in allowed_ips:
        security_event("internal_radius_unauthorized_router_ip", subject_id=client_ip)
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Routeur non autorisé",
        )

    return x_internal_api_key, client_ip


@router.post("/authenticate")
def radius_authenticate(
    request: Request,
    response: Response,
    _: tuple[str, str] = Depends(verify_internal_api_key),
    __: None = Depends(check_radius_rate_limit),
    db: Session = Depends(get_db),
    auth_data: RadiusAuthenticateRequest = None,
) -> dict:
    """
    Endpoint interne pour l'authentification RADIUS.
    
    Appelé par FreeRADIUS via le module REST pour vérifier les identifiants
    et récupérer les attributs de connexion (débit, timeout, etc.).
    """
    # Validation des champs requis
    if not auth_data or not auth_data.username or not auth_data.password:
        security_event("internal_radius_missing_credentials")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Identifiants manquants",
        )

    # Authentification
    authenticated, reason_code, user, profile = RadiusAuthenticationService.authenticate_user(
        db=db,
        username=auth_data.username,
        password=auth_data.password,
        calling_station_id=auth_data.calling_station_id,
    )

    if not authenticated:
        security_event("internal_radius_auth_failed", subject_id=auth_data.username)
        return {
            "authenticated": False,
            "reason": reason_code,
        }

    # Construction de la réponse avec les attributs réseau
    network_profile = None
    if profile is not None:
        network_profile = {
            "download_rate_kbps": profile.download_rate_kbps,
            "upload_rate_kbps": profile.upload_rate_kbps,
            "session_timeout_minutes": profile.session_timeout_minutes,
        }

    security_event("internal_radius_auth_success", subject_id=str(user.id) if user else None)

    return {
        "authenticated": True,
        "user_id": str(user.id) if user else None,
        "category": user.category if user else None,
        "network_profile": network_profile,
    }


@router.post("/accounting")
def radius_accounting(
    request: Request,
    _: tuple[str, str] = Depends(verify_internal_api_key),
    __: None = Depends(check_radius_rate_limit),
    db: Session = Depends(get_db),
    accounting_data: RadiusAccountingRequest = None,
) -> dict:
    """
    Endpoint interne pour le traitement des événements RADIUS Accounting.
    
    Traite les événements Start, Interim-Update et Stop de manière idempotente.
    """
    if not accounting_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Données accounting manquantes",
        )

    if accounting_data.event_type not in ("Start", "Interim-Update", "Stop"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Type d'événement invalide",
        )

    # Conversion du schéma de requête vers le schéma Pydantic interne
    from datetime import datetime
    from app.schemas.network import RadiusAccountingCreate

    try:
        accounting_create = RadiusAccountingCreate(
            radius_session_id=accounting_data.radius_session_id,
            nas_identifier=accounting_data.nas_identifier,
            router_id=None,  # Sera déterminé par FreeRADIUS
            user_id=None,  # Sera déterminé par lookup username
            framed_ip_address=accounting_data.framed_ip_address,
            calling_station_id=accounting_data.calling_station_id,
            event_timestamp=datetime.fromisoformat(accounting_data.event_timestamp),
            session_start_time=datetime.fromisoformat(accounting_data.session_start_time),
            session_stop_time=datetime.fromisoformat(accounting_data.session_stop_time) if accounting_data.session_stop_time else None,
            acct_session_time=accounting_data.acct_session_time,
            input_octets=accounting_data.input_octets,
            output_octets=accounting_data.output_octets,
            input_gigawords=accounting_data.input_gigawords,
            output_gigawords=accounting_data.output_gigawords,
            terminate_cause=accounting_data.terminate_cause,
        )
    except Exception as e:
        logger.error(f"Données accounting invalides: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Données accounting invalides",
        )

    # Traitement de l'événement
    accounting = RadiusAccountingService.process_accounting_event(
        db=db,
        event_type=accounting_data.event_type,
        data=accounting_create,
    )

    security_event("internal_radius_accounting_processed", subject_id=accounting_data.radius_session_id)

    return {
        "status": "processed",
        "accounting_id": str(accounting.id),
    }
