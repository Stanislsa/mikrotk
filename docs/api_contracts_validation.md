# Validation des Contrats API RADIUS

**Date** : 7 décembre 2026  
**Phase** : PHASE 2D.3.2 — Validation complète des contrats API  
**Version** : 1.0

---

## 1. Vue d'ensemble

Ce document décrit la validation des contrats API pour les endpoints RADIUS internes, réalisée sans connexion à PostgreSQL ni installation de FreeRADIUS.

**Endpoints validés** :
- `POST /api/v1/internal/radius/authenticate`
- `POST /api/v1/internal/radius/accounting`

---

## 2. Contrats API

### 2.1 POST /api/v1/internal/radius/authenticate

**Description** : Authentification RADIUS via délégation à FastAPI

**En-têtes requis** :
- `X-Internal-API-Key`: Clé d'authentification entre services

**Corps de requête (JSON)** :
```json
{
  "username": "string (requis)",
  "password": "string (requis)",
  "calling_station_id": "string (optionnel)"
}
```

**Réponse en cas de succès (200)** :
```json
{
  "authenticated": true,
  "user_id": "uuid",
  "category": "student|teacher|staff|administrator|none",
  "network_profile": {
    "download_rate_kbps": 10000,
    "upload_rate_kbps": 5000,
    "session_timeout_minutes": 60
  }
}
```

**Réponse en cas d'échec (200)** :
```json
{
  "authenticated": false,
  "reason": "string"
}
```

**Codes HTTP** :
- `200`: Authentification traitée (succès ou échec)
- `400`: Identifiants manquants
- `401`: API key manquante ou invalide
- `403`: IP non autorisée
- `429`: Trop de requêtes (rate limiting)
- `500`: Erreur serveur

**Validation Pydantic** :
- `username`: requis
- `password`: requis
- `calling_station_id`: optionnel

---

### 2.2 POST /api/v1/internal/radius/accounting

**Description** : Traitement des événements RADIUS Accounting

**En-têtes requis** :
- `X-Internal-API-Key`: Clé d'authentification entre services

**Corps de requête (JSON)** :
```json
{
  "event_type": "Start|Interim-Update|Stop (requis)",
  "radius_session_id": "string (requis)",
  "nas_identifier": "string (requis)",
  "username": "string (optionnel)",
  "nas_ip_address": "string (optionnel)",
  "framed_ip_address": "string (optionnel)",
  "calling_station_id": "string (optionnel)",
  "event_timestamp": "ISO8601 datetime (requis)",
  "session_start_time": "ISO8601 datetime (requis)",
  "session_stop_time": "ISO8601 datetime (optionnel)",
  "acct_session_time": "integer (optionnel)",
  "input_octets": "integer (optionnel)",
  "output_octets": "integer (optionnel)",
  "input_gigawords": "integer (optionnel)",
  "output_gigawords": "integer (optionnel)",
  "terminate_cause": "string (optionnel)"
}
```

**Réponse en cas de succès (200)** :
```json
{
  "status": "processed",
  "accounting_id": "uuid"
}
```

**Codes HTTP** :
- `200`: Événement traité
- `400`: Type d'événement invalide
- `401`: API key manquante ou invalide
- `403`: IP non autorisée
- `422`: Données invalides (Pydantic)
- `429`: Trop de requêtes (rate limiting)
- `500`: Erreur serveur

**Validation Pydantic** :
- `event_type`: requis, doit être "Start", "Interim-Update" ou "Stop"
- `radius_session_id`: requis, max 64 caractères
- `nas_identifier`: requis, max 128 caractères
- `event_timestamp`: requis, ISO8601 datetime
- `session_start_time`: requis, ISO8601 datetime
- Autres champs: optionnels

---

## 3. Sécurité

### 3.1 Protection des Secrets

**Mot de passe** :
- Jamais inclus dans les réponses
- Jamais inclus dans les logs
- Comparaison sécurisée avec `secrets.compare_digest()`

**Clé API** :
- Transmise uniquement via en-tête HTTP
- Jamais incluse dans les réponses
- Comparaison sécurisée avec `secrets.compare_digest()`

### 3.2 Rate Limiting

**Configuration** : `INTERNAL_RADIUS_RATE_LIMIT` (défaut: 100/minute)

**Portée** : Par IP TCP (FreeRADIUS)

**Réponse** : HTTP 429 avec message "Trop de requêtes. Veuillez réessayer plus tard."

**Limitation** : En mémoire, limitée à un processus FastAPI

---

## 4. Cohérence Temporelle Accounting

### 4.1 Rejet des Événements Rétroactifs

Un événement avec un `event_timestamp` antérieur à l'état actuel de la session est ignoré.

**Log** : "Événement rétroactif ignoré: session={radius_session_id}"

### 4.2 Protection des Sessions Terminées

- Interim-Update sur session terminée : ignoré
- Stop sur session déjà terminée : accepté seulement si `session_stop_time` plus récent

### 4.3 Idempotence

**Clé d'idempotence** : `(radius_session_id, nas_identifier)`

Deux NAS différents ne partagent pas la même session logique.

---

## 5. Tests Réalisés

### 5.1 Tests Unitaires (50/50 passants)

**Fichiers** :
- `tests/unit/test_internal_radius_api.py` (8 tests)
- `tests/unit/test_rate_limit.py` (7 tests)
- Autres tests unitaires (35 tests)

### 5.2 Tests d'Intégration Contractuels (7/21 passants, 14 skip)

**Fichier** : `tests/integration/test_radius_api_contracts.py`

**Tests passants** (sans DB) :
- Validation Pydantic des champs requis
- Absence de mot de passe dans les réponses
- Absence de secrets dans les réponses d'erreur

**Tests skip** (nécessitent DB ou configuration) :
- Validation complète des réponses
- Tests de rate limiting réel
- Tests d'authentification API key

---

## 6. Limitations de Validation

### 6.1 Non Validé (conformément aux instructions)

- ❌ Intégration avec FreeRADIUS réel
- ❌ Base de données PostgreSQL réelle
- ❌ Migration Alembic appliquée
- ❌ Tests de rate limiting avec dépassement réel
- ❌ Tests d'authentification avec utilisateurs réels
- ❌ Tests d'Accounting avec événements réels

### 6.2 Validé

- ✅ Schemas Pydantic corrects
- ✅ Validation des champs requis
- ✅ Format JSON attendu
- ✅ Codes HTTP documentés
- ✅ Absence de secrets dans les réponses
- ✅ Cohérence temporelle implémentée
- ✅ Rate limiting intégré
- ✅ Tests unitaires passants (50/50)
- ✅ Tests contractuels partiels (7/21)

---

## 7. Recommandations

### 7.1 Pour la Phase 2D.3.3 (WSL)

Avant d'installer WSL et Ubuntu :
- Confirmer que les contrats API sont satisfaisants
- Valider que l'architecture de confiance NAS est acceptée

### 7.2 Pour la Phase 2D.3.4 (FreeRADIUS)

Lors de l'installation de FreeRADIUS :
- Configurer le module REST avec les endpoints FastAPI
- Configurer TLS avec validation du certificat
- Tester la chaîne complète MikroTik → FreeRADIUS → FastAPI

### 7.3 Pour la Phase 2D.3.5 (Intégration)

Lors de l'intégration complète :
- Exécuter les tests skip avec DB réelle
- Tester avec FreeRADIUS réel
- Valider les réponses Access-Accept/Access-Reject
- Valider les événements Accounting Start/Interim-Update/Stop

---

## 8. Conclusion

Les contrats API RADIUS ont été validés dans la mesure du possible sans base de données ni FreeRADIUS. Les schemas Pydantic sont corrects, la sécurité est en place, et les tests unitaires passent (50/50).

**État** :
- ✅ Contrats API documentés
- ✅ Schemas Pydantic validés
- ✅ Sécurité implémentée
- ✅ Rate limiting intégré
- ✅ Cohérence temporelle renforcée
- ⚠️ Tests d'intégration complets nécessitent DB et FreeRADIUS

**Prêt pour** : Phase 2D.3.3 (Installation WSL, après autorisation)

---

**Rédigé par** : Cascade (Assistant IA)  
**Date** : 7 décembre 2026  
**Version** : 1.0
