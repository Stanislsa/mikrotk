"""Middleware de limitation de débit pour les endpoints RADIUS."""
from __future__ import annotations

import time
from collections import defaultdict
from typing import Annotated

from fastapi import HTTPException, Request, status
from fastapi.security.utils import get_authorization_scheme_param

from app.core.config import settings


class RateLimiter:
    """Limiteur de débit simple en mémoire par IP."""
    
    def __init__(self, limit: int = 100, window: int = 60):
        """
        Initialise le limiteur de débit.
        
        Args:
            limit: Nombre maximum de requêtes par fenêtre
            window: Fenêtre de temps en secondes
        """
        self.limit = limit
        self.window = window
        self.requests: defaultdict[str, list[float]] = defaultdict(list)
    
    def is_allowed(self, key: str) -> bool:
        """
        Vérifie si une requête est autorisée.
        
        Args:
            key: Clé d'identification (IP, NAS identifier, etc.)
            
        Returns:
            True si autorisé, False sinon
        """
        now = time.time()
        
        # Nettoyer les requêtes anciennes
        self.requests[key] = [
            timestamp for timestamp in self.requests[key]
            if timestamp > now - self.window
        ]
        
        # Vérifier la limite
        if len(self.requests[key]) >= self.limit:
            return False
        
        # Enregistrer la requête
        self.requests[key].append(now)
        return True
    
    def reset(self, key: str | None = None) -> None:
        """
        Réinitialise les compteurs.
        
        Args:
            key: Clé spécifique à réinitialiser, ou None pour tout réinitialiser
        """
        if key is None:
            self.requests.clear()
        elif key in self.requests:
            del self.requests[key]


# Instance globale du limiteur (limitée à ce processus)
_radius_rate_limiter: RateLimiter | None = None


def get_radius_rate_limiter() -> RateLimiter:
    """
    Retourne l'instance du limiteur de débit RADIUS.
    
    Returns:
        Instance de RateLimiter configurée
    """
    global _radius_rate_limiter
    if _radius_rate_limiter is None:
        limit = getattr(settings, "internal_radius_rate_limit", 100)
        _radius_rate_limiter = RateLimiter(limit=limit, window=60)
    return _radius_rate_limiter


def check_radius_rate_limit(request: Request) -> None:
    """
    Vérifie la limitation de débit pour les endpoints RADIUS.
    
    Args:
        request: Requête FastAPI
        
    Raises:
        HTTPException: Si la limite est dépassée
    """
    # Utiliser l'IP TCP comme clé de limitation
    client_ip = request.client.host if request.client else "unknown"
    
    # Utiliser également nas_identifier si disponible dans le body
    # Note: Cela nécessite de lire le body, ce qui peut coûteux
    # Pour l'instant, on se base uniquement sur l'IP TCP
    
    limiter = get_radius_rate_limiter()
    
    if not limiter.is_allowed(client_ip):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Trop de requêtes. Veuillez réessayer plus tard.",
        )
