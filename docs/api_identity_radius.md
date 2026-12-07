# API Interne RADIUS — Documentation

**Date** : 7 décembre 2026  
**Phase** : PHASE 2D.2 — Extension du modèle d'identité et préparation RADIUS  
**Version** : 1.0

---

## 1. Vue d'ensemble

L'API interne RADIUS fournit deux endpoints pour l'intégration avec FreeRADIUS via le module REST :

- `POST /api/v1/internal/radius/authenticate` : Authentification des utilisateurs
- `POST /api/v1/internal/radius/accounting` : Traitement des événements Accounting

Ces endpoints ne sont **pas accessibles publiquement** et nécessitent une authentification entre services.

---

## 2. Sécurité

### 2.1 Authentification

**Headers requis** :
```
X-Internal-API-Key: <secret>
```

**Variables d'environnement** :
- `INTERNAL_API_KEY` : Clé secrète pour l'authentification entre services
- `ALLOWED_ROUTER_IPS` : Liste d'IPs autorisées séparées par des virgules

**Validation** :
- API key obligatoire et doit correspondre à `INTERNAL_API_KEY`
- IP du routeur récupérée depuis la connexion TCP (`request.client.host`) et vérifiée contre `ALLOWED_ROUTER_IPS`
- Toute erreur d'authentification renvoie HTTP 401 ou 403

**Note de sécurité** : L'IP du routeur n'est plus extraite d'un en-tête HTTP falsifiable, mais de la connexion TCP réelle.

### 2.2 Transport

**HTTPS obligatoire** entre FreeRADIUS et FastAPI.

**TLS 1.2+** minimum avec validation du certificat côté FreeRADIUS.

### 2.3 Rate Limiting

**Endpoint spécifique** : Rate limiting séparé pour `/internal/radius/*`

**Par routeur** : Basé sur `X-Router-IP`

**Limite** : Configurable via `INTERNAL_RADIUS_RATE_LIMIT` (défaut: 100 requêtes par fenêtre)

### 2.4 Journalisation

**Sans secrets** : Aucun mot de passe dans les logs

**Sanitisation** : Mot de passe remplacé par `***`

**Événements** :
- `internal_radius_auth_success` : Authentification réussie
- `internal_radius_auth_failed` : Échec d'authentification
- `internal_radius_accounting_processed` : Événement accounting traité
- `internal_radius_missing_api_key` : API key manquante
- `internal_radius_invalid_api_key` : API key invalide
- `internal_radius_unauthorized_router_ip` : IP de routeur non autorisée

---

## 3. Endpoints

### 3.1 POST /api/v1/internal/radius/authenticate

Authentifie un utilisateur pour RADIUS et renvoie les attributs de connexion.

#### Requête

**Headers** :
```
Content-Type: application/json
X-Internal-API-Key: <secret>
X-Router-IP: <router_ip>
```

**Body** :
```json
{
  "username": "ETU2026001",
  "password": "mot_de_passe",
  "calling_station_id": "AA:BB:CC:DD:EE:FF",
  "nas_ip_address": "192.168.1.1",
  "nas_port_id": "0"
}
```

**Champs** :
- `username` (string, requis) : Identifiant de l'utilisateur
- `password` (string, requis) : Mot de passe en clair (PAP)
- `calling_station_id` (string, optionnel) : Adresse MAC du client
- `nas_ip_address` (string, optionnel) : Adresse IP du NAS
- `nas_port_id` (string, optionnel) : Identifiant du port NAS

#### Réponse Succès (HTTP 200)

```json
{
  "authenticated": true,
  "user_id": "uuid",
  "category": "student",
  "network_profile": {
    "download_rate_kbps": 10000,
    "upload_rate_kbps": 5000,
    "session_timeout_minutes": 480
  }
}
```

**Champs** :
- `authenticated` (boolean) : `true` si authentification réussie
- `user_id` (string) : UUID de l'utilisateur
- `category` (string) : Catégorie de l'utilisateur
- `network_profile` (object, optionnel) : Attributs réseau
  - `download_rate_kbps` (integer, optionnel) : Débit descendant
  - `upload_rate_kbps` (integer, optionnel) : Débit montant
  - `session_timeout_minutes` (integer, optionnel) : Timeout de session

#### Réponse Échec (HTTP 200)

```json
{
  "authenticated": false,
  "reason": "invalid_credentials"
}
```

**Codes de raison** :
- `invalid_credentials` : Mot de passe incorrect ou utilisateur inexistant
- `account_inactive` : Compte désactivé (`is_active = false`)
- `account_suspended` : Compte suspendu (`suspended_at IS NOT NULL`)
- `category_not_authorized` : Catégorie non autorisée pour accès réseau
- `no_network_assignment` : Aucune affectation réseau active
- `assignment_not_started` : Affectation pas encore commencée
- `assignment_expired` : Affectation expirée
- `network_profile_inactive` : Profil réseau désactivé

#### Erreurs (HTTP 4xx/5xx)

- `400` : Données JSON invalides ou champs manquants
- `401` : API key manquante ou invalide
- `403` : IP de routeur non autorisée
- `500` : Erreur serveur interne

#### Vérifications Effectuées

1. Validation API key
2. Validation routeur autorisé (IP whitelist)
3. Vérification mot de passe Argon2id
4. Vérification `is_active = true`
5. Vérification `suspended_at IS NULL`
6. Vérification catégorie autorisée (student, teacher, staff)
7. Vérification affectation réseau active
8. Vérification contraintes temporelles de l'affectation
9. Vérification profil réseau actif

---

### 3.2 POST /api/v1/internal/radius/accounting

Traite les événements RADIUS Accounting (Start, Interim-Update, Stop).

#### Requête

**Headers** :
```
Content-Type: application/json
X-Internal-API-Key: <secret>
```

**Note** : L'IP du routeur est automatiquement extraite de la connexion TCP et vérifiée contre la whitelist.

**Body** :
```json
{
  "event_type": "Start",
  "radius_session_id": "session_12345",
  "nas_identifier": "192.168.1.1",
  "username": "ETU2026001",
  "nas_ip_address": "192.168.1.1",
  "framed_ip_address": "10.0.0.100",
  "calling_station_id": "AA:BB:CC:DD:EE:FF",
  "event_timestamp": "2026-12-07T10:00:00Z",
  "session_start_time": "2026-12-07T10:00:00Z",
  "session_stop_time": null,
  "acct_session_time": 0,
  "input_octets": 0,
  "output_octets": 0,
  "input_gigawords": 0,
  "output_gigawords": 0,
  "terminate_cause": null
}
```

**Champs** :
- `event_type` (string, requis) : `Start`, `Interim-Update`, ou `Stop`
- `radius_session_id` (string, requis) : Identifiant de session RADIUS
- `nas_identifier` (string, requis) : Identifiant NAS immuable (IP ou identifiant)
- `username` (string, optionnel) : Nom d'utilisateur
- `nas_ip_address` (string, optionnel) : Adresse IP du NAS
- `framed_ip_address` (string, optionnel) : Adresse IP assignée
- `calling_station_id` (string, optionnel) : Adresse MAC du client
- `event_timestamp` (datetime, requis) : Horodatage de l'événement
- `session_start_time` (datetime, requis) : Début de session
- `session_stop_time` (datetime, optionnel) : Fin de session
- `acct_session_time` (integer, optionnel) : Durée de session en secondes
- `input_octets` (integer, optionnel) : Octets entrants
- `output_octets` (integer, optionnel) : Octets sortants
- `input_gigawords` (integer, optionnel) : Gigawords entrants
- `output_gigawords` (integer, optionnel) : Gigawords sortants
- `terminate_cause` (string, optionnel) : Cause de terminaison

#### Réponse Succès (HTTP 200)

```json
{
  "status": "processed",
  "accounting_id": "uuid"
}
```

**Champs** :
- `status` (string) : `processed`
- `accounting_id` (string) : UUID de l'enregistrement accounting

#### Erreurs (HTTP 4xx/5xx)

- `400` : Données JSON invalides, type d'événement invalide
- `401` : API key manquante ou invalide
- `403` : IP de routeur non autorisée
- `500` : Erreur serveur interne

#### Idempotence

**Clé d'idempotence** : `(radius_session_id, router_id)`

**Comportement** :
- `Start` : Crée une nouvelle ligne si n'existe pas
- `Interim-Update` : Met à jour la ligne existante
- `Stop` : Met à jour `session_stop_time`, `acct_session_time`, `terminate_cause`

**Gestion du désordre** :
- Un événement Stop ne peut pas être écrasé par un ancien Interim-Update
- Seuls les événements plus récents mettent à jour les compteurs

---

## 4. Configuration FreeRADIUS

### 4.1 Module REST

Le module REST FreeRADIUS doit être configuré pour appeler l'API interne FastAPI.

**Exemple de configuration** (à adapter selon la version FreeRADIUS) :

```
rest {
    uri = "https://mikrotik-manager.example.com/api/v1/internal/radius/authenticate"
    method = "post"
    body = "json"
    header {
        X-Internal-API-Key = "${INTERNAL_API_KEY}"
        X-Router-IP = "%{NAS-IP-Address}"
    }
    tls {
        ca_file = /etc/ssl/certs/ca.pem
        verify_cert = yes
    }
}
```

### 4.2 Accounting

Pour le traitement des événements Accounting, un deuxième module REST doit être configuré :

```
rest_accounting {
    uri = "https://mikrotik-manager.example.com/api/v1/internal/radius/accounting"
    method = "post"
    body = "json"
    header {
        X-Internal-API-Key = "${INTERNAL_API_KEY}"
        X-Router-IP = "%{NAS-IP-Address}"
    }
    tls {
        ca_file = /etc/ssl/certs/ca.pem
        verify_cert = yes
    }
}
```

---

## 5. Variables d'Environnement

| Variable | Description | Exemple |
|----------|-------------|---------|
| `INTERNAL_API_KEY` | Clé secrète pour l'authentification entre services | `your-secret-key-here` |
| `ALLOWED_ROUTER_IPS` | Liste d'IPs autorisées séparées par des virgules | `192.168.1.1,192.168.1.2` |
| `INTERNAL_RADIUS_RATE_LIMIT` | Limite de rate limiting pour endpoints RADIUS | `100` |

---

## 6. Exemples d'Utilisation

### 6.1 Authentification Réussie

**Requête** :
```bash
curl -X POST https://mikrotik-manager.example.com/api/v1/internal/radius/authenticate \
  -H "Content-Type: application/json" \
  -H "X-Internal-API-Key: your-secret-key" \
  -H "X-Router-IP: 192.168.1.1" \
  -d '{
    "username": "ETU2026001",
    "password": "SecurePass123!",
    "calling_station_id": "AA:BB:CC:DD:EE:FF"
  }'
```

**Réponse** :
```json
{
  "authenticated": true,
  "user_id": "550e8400-e29b-41d4-a716-446655440000",
  "category": "student",
  "network_profile": {
    "download_rate_kbps": 10000,
    "upload_rate_kbps": 5000,
    "session_timeout_minutes": 480
  }
}
```

### 6.2 Authentification Échouée (Mot de passe incorrect)

**Requête** :
```bash
curl -X POST https://mikrotik-manager.example.com/api/v1/internal/radius/authenticate \
  -H "Content-Type: application/json" \
  -H "X-Internal-API-Key: your-secret-key" \
  -H "X-Router-IP: 192.168.1.1" \
  -d '{
    "username": "ETU2026001",
    "password": "WrongPassword"
  }'
```

**Réponse** :
```json
{
  "authenticated": false,
  "reason": "invalid_credentials"
}
```

### 6.3 Accounting Start

**Requête** :
```bash
curl -X POST https://mikrotik-manager.example.com/api/v1/internal/radius/accounting \
  -H "Content-Type: application/json" \
  -H "X-Internal-API-Key: your-secret-key" \
  -d '{
    "event_type": "Start",
    "radius_session_id": "session_12345",
    "nas_identifier": "192.168.1.1",
    "username": "ETU2026001",
    "nas_ip_address": "192.168.1.1",
    "framed_ip_address": "10.0.0.100",
    "calling_station_id": "AA:BB:CC:DD:EE:FF",
    "event_timestamp": "2026-12-07T10:00:00Z",
    "session_start_time": "2026-12-07T10:00:00Z",
    "acct_session_time": 0,
    "input_octets": 0,
    "output_octets": 0
  }'
```

**Réponse** :
```json
{
  "status": "processed",
  "accounting_id": "550e8400-e29b-41d4-a716-446655440001"
}
```

### 6.4 Accounting Stop

**Requête** :
```bash
curl -X POST https://mikrotik-manager.example.com/api/v1/internal/radius/accounting \
  -H "Content-Type: application/json" \
  -H "X-Internal-API-Key: your-secret-key" \
  -d '{
    "event_type": "Stop",
    "radius_session_id": "session_12345",
    "nas_identifier": "192.168.1.1",
    "username": "ETU2026001",
    "nas_ip_address": "192.168.1.1",
    "framed_ip_address": "10.0.0.100",
    "event_timestamp": "2026-12-07T11:30:00Z",
    "session_start_time": "2026-12-07T10:00:00Z",
    "session_stop_time": "2026-12-07T11:30:00Z",
    "acct_session_time": 5400,
    "input_octets": 1048576,
    "output_octets": 524288,
    "terminate_cause": "User-Request"
  }'
```

**Réponse** :
```json
{
  "status": "processed",
  "accounting_id": "550e8400-e29b-41d4-a716-446655440001"
}
```

---

## 7. Notes de Sécurité

### 7.1 Protection contre les Attaques

- **Rate limiting** : Protection contre les attaques par force brute
- **IP whitelist** : Seuls les routeurs autorisés peuvent appeler l'API
- **HTTPS** : Protection contre l'écoute et le MITM
- **API key** : Protection contre les appels non autorisés

### 7.2 Rotation de l'API Key

L'API key peut être rotée en modifiant la variable d'environnement `INTERNAL_API_KEY` et en redémarrant le service FastAPI.

### 7.3 Logs

Les logs ne contiennent jamais de mots de passe en clair. Les mots de passe sont remplacés par `***` avant journalisation.

---

**Rédigé par** : Cascade (Assistant IA)  
**Date** : 7 décembre 2026  
**Version** : 1.0
