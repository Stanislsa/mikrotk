# Limitation de Débit RADIUS

**Date** : 7 décembre 2026  
**Phase** : PHASE 2D.3.1.1 — Finalisation sécurité  
**Version** : 1.0

---

## 1. Vue d'ensemble

La limitation de débit (rate limiting) protège les endpoints RADIUS internes contre les abus et les attaques par déni de service.

**Endpoints protégés** :
- `POST /api/v1/internal/radius/authenticate`
- `POST /api/v1/internal/radius/accounting`

---

## 2. Implémentation

### 2.1 Architecture

**Type** : Limiteur en mémoire (in-memory)

**Portée** : Par processus FastAPI

**Clé de limitation** : Adresse IP TCP du client (FreeRADIUS)

**Fichier** : `backend/app/core/rate_limit.py`

### 2.2 Configuration

**Variable d'environnement** : `INTERNAL_RADIUS_RATE_LIMIT`

**Défaut** : 100 requêtes par minute

**Plage** : 1 à 1000

**Fenêtre de temps** : 60 secondes

### 2.3 Fonctionnement

```python
class RateLimiter:
    def __init__(self, limit: int = 100, window: int = 60):
        self.limit = limit
        self.window = window
        self.requests: defaultdict[str, list[float]] = defaultdict(list)
    
    def is_allowed(self, key: str) -> bool:
        # Nettoyer les requêtes anciennes
        # Vérifier la limite
        # Enregistrer la requête
```

**Algorithme** :
1. Nettoyer les requêtes antérieures à la fenêtre de temps
2. Compter les requêtes restantes
3. Si le compte >= limite, refuser
4. Sinon, enregistrer la requête et autoriser

---

## 3. Intégration

### 3.1 Middleware FastAPI

**Fonction** : `check_radius_rate_limit(request: Request)`

**Dépendance** : Ajoutée aux endpoints RADIUS

```python
@router.post("/authenticate")
def radius_authenticate(
    request: Request,
    response: Response,
    _: tuple[str, str] = Depends(verify_internal_api_key),
    __: None = Depends(check_radius_rate_limit),  # Rate limiting
    db: Session = Depends(get_db),
    auth_data: RadiusAuthenticateRequest = None,
) -> dict:
```

### 3.2 Réponse HTTP

**Code** : `429 Too Many Requests`

**Message** : "Trop de requêtes. Veuillez réessayer plus tard."

---

## 4. Limitations

### 4.1 Processus Unique

**Problème** : Le limiteur est en mémoire et limité à chaque processus FastAPI.

**Impact** : Si plusieurs workers sont utilisés (gunicorn, uvicorn workers), chaque worker a son propre compteur.

**Conséquence** : La limite effective est multipliée par le nombre de workers.

**Exemple** :
- Limite configurée : 100 requêtes/minute
- 4 workers : 400 requêtes/minute effectives

### 4.2 Redémarrage

**Problème** : Les compteurs sont perdus lors du redémarrage du processus.

**Impact** : Les limites sont réinitialisées après redémarrage.

### 4.3 Distribution

**Problème** : Pas de synchronisation entre plusieurs instances FastAPI.

**Impact** : Si plusieurs serveurs sont utilisés derrière un load balancer, chaque serveur a son propre compteur.

---

## 5. Recommandations

### 5.1 Pour le Développement

L'implémentation actuelle est suffisante pour :
- Le développement local
- Les tests unitaires
- Les environnements à worker unique

### 5.2 Pour la Production

Pour une production robuste, envisager :

**Option 1 : Stockage partagé**
- Redis pour les compteurs partagés
- Memcached comme alternative
- Base de données pour la persistance

**Option 2 : Bibliothèques spécialisées**
- `slowapi` : Rate limiting pour FastAPI
- `fastapi-limiter` : Middleware avec Redis
- `aioredis` : Client Redis asynchrone

**Option 3 : Reverse Proxy**
- Nginx rate limiting
- HAProxy rate limiting
- Cloudflare rate limiting

---

## 6. Tests

### 6.1 Tests Unitaires

**Fichier** : `backend/tests/unit/test_rate_limit.py`

**Tests** :
- `test_rate_limiter_basic` : Fonctionnement basique
- `test_rate_limiter_window_expiry` : Expiration de la fenêtre
- `test_rate_limiter_multiple_keys` : Clés indépendantes
- `test_rate_limiter_reset` : Réinitialisation
- `test_rate_limiter_reset_all` : Réinitialisation globale
- `test_get_radius_rate_limiter_singleton` : Singleton global
- `test_rate_limiter_config_from_settings` : Configuration

**Résultat** : 7/7 tests passent

### 6.2 Tests d'Intégration

À réaliser lors de la Phase 2D.3.5 (intégration FreeRADIUS) :
- Test avec FreeRADIUS réel
- Test de la réponse HTTP 429
- Test de la fenêtre de temps
- Test avec plusieurs workers

---

## 7. Sécurité

### 7.1 Protection Contre les Attaques

**Attaques mitigées** :
- Déni de service (DoS) par requêtes massives
- Attaques par force brute sur l'authentification
- Spam d'événements Accounting

### 7.2 Limites de Protection

**Non protégé contre** :
- Attaques distribuées (DDoS) depuis plusieurs IPs
- Attaques coordonnées depuis plusieurs workers
- Attaques au niveau réseau (SYN flood, etc.)

**Recommandation** : Compléter avec :
- Firewall réseau
- Rate limiting au niveau reverse proxy
- Monitoring et alertes

---

## 8. Configuration Exemple

### 8.1 .env

```bash
# Limite de débit RADIUS (requêtes par minute)
INTERNAL_RADIUS_RATE_LIMIT=100
```

### 8.2 Production

```bash
# Limite plus stricte pour la production
INTERNAL_RADIUS_RATE_LIMIT=50
```

### 8.3 Développement

```bash
# Limite plus permissive pour le développement
INTERNAL_RADIUS_RATE_LIMIT=200
```

---

## 9. Monitoring

### 9.1 Logs

Les événements de limitation ne sont pas actuellement journalisés.

**Recommandation** : Ajouter des logs pour :
- Requêtes refusées (429)
- Compteurs de limitation
- IPs limitées

### 9.2 Métriques

À implémenter :
- Nombre de requêtes refusées par IP
- Taux de refus global
- Distribution des requêtes par IP

---

## 10. Conclusion

La limitation de débit est implémentée et fonctionnelle pour les besoins actuels. Pour une production robuste avec plusieurs workers, une implémentation basée sur Redis ou un reverse proxy est recommandée.

**État actuel** :
- ✅ Implémentation en mémoire fonctionnelle
- ✅ Tests unitaires passants
- ✅ Intégration aux endpoints RADIUS
- ⚠️ Limitation à un seul processus
- ⚠️ Pas de synchronisation entre workers

**Prochaines étapes** :
- Évaluer les besoins de production
- Choisir une solution distribuée si nécessaire
- Implémenter le monitoring et les alertes

---

**Rédigé par** : Cascade (Assistant IA)  
**Date** : 7 décembre 2026  
**Version** : 1.0
