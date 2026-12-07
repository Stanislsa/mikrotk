"""Tests pour le middleware de limitation de débit."""
import time
import pytest

from app.core.rate_limit import RateLimiter, get_radius_rate_limiter


def test_rate_limiter_basic():
    """Test le fonctionnement basique du limiteur de débit."""
    limiter = RateLimiter(limit=5, window=60)
    
    # 5 requêtes doivent être autorisées
    for i in range(5):
        assert limiter.is_allowed("test_key") is True
    
    # La 6ème doit être refusée
    assert limiter.is_allowed("test_key") is False


def test_rate_limiter_window_expiry():
    """Test l'expiration de la fenêtre de temps."""
    limiter = RateLimiter(limit=2, window=1)  # 2 requêtes par seconde
    
    # 2 requêtes autorisées
    assert limiter.is_allowed("test_key") is True
    assert limiter.is_allowed("test_key") is True
    
    # La 3ème refusée
    assert limiter.is_allowed("test_key") is False
    
    # Attendre l'expiration de la fenêtre
    time.sleep(1.1)
    
    # Nouvelle requête autorisée
    assert limiter.is_allowed("test_key") is True


def test_rate_limiter_multiple_keys():
    """Test que différentes clés ont des compteurs indépendants."""
    limiter = RateLimiter(limit=2, window=60)
    
    # 2 requêtes pour key1
    assert limiter.is_allowed("key1") is True
    assert limiter.is_allowed("key1") is True
    assert limiter.is_allowed("key1") is False
    
    # key2 doit avoir son propre compteur
    assert limiter.is_allowed("key2") is True
    assert limiter.is_allowed("key2") is True
    assert limiter.is_allowed("key2") is False


def test_rate_limiter_reset():
    """Test la réinitialisation des compteurs."""
    limiter = RateLimiter(limit=2, window=60)
    
    # Remplir le compteur
    assert limiter.is_allowed("test_key") is True
    assert limiter.is_allowed("test_key") is True
    assert limiter.is_allowed("test_key") is False
    
    # Réinitialiser
    limiter.reset("test_key")
    
    # Compteur réinitialisé
    assert limiter.is_allowed("test_key") is True


def test_rate_limiter_reset_all():
    """Test la réinitialisation de tous les compteurs."""
    limiter = RateLimiter(limit=2, window=60)
    
    # Remplir plusieurs compteurs
    assert limiter.is_allowed("key1") is True
    assert limiter.is_allowed("key2") is True
    
    # Réinitialiser tout
    limiter.reset()
    
    # Tous les compteurs réinitialisés
    assert limiter.is_allowed("key1") is True
    assert limiter.is_allowed("key2") is True


def test_get_radius_rate_limiter_singleton():
    """Test que le limiteur global est un singleton."""
    limiter1 = get_radius_rate_limiter()
    limiter2 = get_radius_rate_limiter()
    
    assert limiter1 is limiter2


def test_rate_limiter_config_from_settings():
    """Test que le limiteur utilise la configuration."""
    from app.core.config import settings
    
    limiter = get_radius_rate_limiter()
    
    # La limite doit correspondre à INTERNAL_RADIUS_RATE_LIMIT
    expected_limit = getattr(settings, "internal_radius_rate_limit", 100)
    assert limiter.limit == expected_limit
