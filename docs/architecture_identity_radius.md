# Architecture Identité Centralisée + FreeRADIUS

**Date** : 7 décembre 2026  
**Phase** : PHASE 2D.2 — Extension du modèle d'identité et préparation RADIUS  
**Version** : 1.0

---

## 1. Vue d'ensemble

L'architecture cible vise une gestion centralisée des identités avec PostgreSQL comme référentiel principal, MikroTik Manager comme autorité de gestion et FreeRADIUS comme service d'authentification réseau.

### Principes Fondamentaux

1. **Identité unique** : Un étudiant ou membre du personnel possède un seul identifiant et un seul mot de passe.
2. **Référentiel unique** : PostgreSQL + Argon2id est la seule source de vérité pour les mots de passe.
3. **Séparation des rôles** : Les rôles RBAC (admin, operator, reader) sont distincts des catégories utilisateur (student, teacher, staff).
4. **Accès réseau explicite** : Aucun utilisateur ne reçoit automatiquement un profil réseau.
5. **Accounting fiable** : Une session RADIUS correspond à une seule ligne en base.

---

## 2. Composants de l'Architecture

### 2.1 PostgreSQL (Référentiel Central)

**Rôle** : Stockage des identités, hachages Argon2id, profils réseau et accounting RADIUS.

**Tables principales** :

| Table | Responsabilité |
|-------|----------------|
| `users` | Identité centrale (username, category, matricule, password_hash, suspended_at) |
| `roles` | Rôles RBAC administratifs (admin, operator, reader) |
| `permissions` | Catalogue des permissions RBAC |
| `user_roles` | Association utilisateurs-rôles RBAC |
| `network_access_profiles` | Profils d'accès réseau (débit, timeout, quotas) |
| `user_network_assignments` | Affectation des profils réseau aux utilisateurs |
| `radius_accounting` | Historique des sessions RADIUS |
| `routers` | Inventaire des routeurs MikroTik |

**Extensions PostgreSQL** :
- `btree_gist` : Pour les contraintes d'exclusion sur les affectations réseau temporelles.

### 2.2 MikroTik Manager (FastAPI)

**Rôle** : Service central d'authentification et d'autorisation.

**Responsabilités** :
- Vérification des mots de passe Argon2id
- Gestion des comptes et des statuts
- Gestion des changements de mot de passe
- Contrôle des autorisations RBAC
- Révocation des sessions web
- API interne pour FreeRADIUS (authentification et accounting)

**Endpoints API** :

| Endpoint | Méthode | Description |
|----------|---------|-------------|
| `/api/v1/auth/login` | POST | Connexion web |
| `/api/v1/auth/logout` | POST | Déconnexion web |
| `/api/v1/internal/radius/authenticate` | POST | Authentification RADIUS (interne) |
| `/api/v1/internal/radius/accounting` | POST | Accounting RADIUS (interne) |

### 2.3 FreeRADIUS

**Rôle** : Service d'authentification réseau via protocole RADIUS.

**Configuration** :
- Module REST activé pour déléguer la vérification du mot de passe à FastAPI
- Transport sécurisé vers FastAPI (HTTPS obligatoire)
- Authentification entre services via API key

**Flux d'authentification** :
1. MikroTik HotSpot envoie une demande RADIUS (PAP)
2. FreeRADIUS reçoit la demande
3. Module REST appelle l'API interne FastAPI
4. FastAPI vérifie le mot de passe Argon2id dans PostgreSQL
5. FastAPI renvoie une décision d'authentification
6. FreeRADIUS répond Access-Accept ou Access-Reject au MikroTik

### 2.4 Routeur MikroTik

**Rôle** : Point d'accès réseau et portail captif.

**Configuration** :
- HotSpot HTTPS obligatoire (PAP sécurisé)
- RADIUS client configuré pour utiliser FreeRADIUS
- Transport sécurisé vers FreeRADIUS (RadSec ou tunnel VPN)

**Protocoles supportés** :
- HotSpot avec PAP (via HTTPS)
- Accounting Start, Interim-Update, Stop

---

## 3. Modèle de Données

### 3.1 Table `users` (Étendue)

| Champ | Type | Description |
|-------|------|-------------|
| `id` | UUID | Clé primaire |
| `username` | VARCHAR(64) | Identifiant unique (case-insensitive) |
| `display_name` | VARCHAR(128) | Nom d'affichage |
| `password_hash` | VARCHAR(255) | Hachage Argon2id |
| `is_active` | BOOLEAN | Statut du compte |
| `category` | VARCHAR(32) | Catégorie : student, teacher, staff, administrator, none |
| `matricule` | VARCHAR(64) | Identifiant institutionnel (nullable, unique si non NULL) |
| `suspended_at` | TIMESTAMPTZ | Date de suspension (nullable) |
| `created_at` | TIMESTAMPTZ | Date de création |
| `updated_at` | TIMESTAMPTZ | Date de dernière modification |
| `last_login_at` | TIMESTAMPTZ | Dernière connexion |

**Contraintes** :
- `CHECK (category IN ('student', 'teacher', 'staff', 'administrator', 'none'))`
- `UNIQUE (matricule) WHERE matricule IS NOT NULL`

### 3.2 Table `network_access_profiles`

| Champ | Type | Description |
|-------|------|-------------|
| `id` | UUID | Clé primaire |
| `name` | VARCHAR(128) | Nom du profil (unique) |
| `description` | VARCHAR(255) | Description |
| `download_rate_kbps` | INTEGER | Débit descendant en kbps |
| `upload_rate_kbps` | INTEGER | Débit montant en kbps |
| `session_timeout_minutes` | INTEGER | Durée maximale de session |
| `daily_quota_mb` | INTEGER | Quota journalier en MB |
| `is_active` | BOOLEAN | Statut du profil |
| `created_at` | TIMESTAMPTZ | Date de création |
| `updated_at` | TIMESTAMPTZ | Date de dernière modification |

### 3.3 Table `user_network_assignments`

| Champ | Type | Description |
|-------|------|-------------|
| `id` | UUID | Clé primaire |
| `user_id` | UUID | FK vers users (CASCADE) |
| `network_profile_id` | UUID | FK vers network_access_profiles (RESTRICT) |
| `starts_at` | TIMESTAMPTZ | Début de l'affectation |
| `ends_at` | TIMESTAMPTZ | Fin de l'affectation (nullable) |
| `is_active` | BOOLEAN | Statut de l'affectation |
| `created_at` | TIMESTAMPTZ | Date de création |
| `updated_at` | TIMESTAMPTZ | Date de dernière modification |

**Contraintes** :
- `CHECK (ends_at IS NULL OR ends_at > starts_at)`
- `EXCLUDE USING gist (user_id WITH =, tsrange(starts_at, ends_at) WITH &&)` (sur affectations actives)

**Source de vérité** : Cette table est la seule source pour les affectations réseau.

### 3.4 Table `radius_accounting`

| Champ | Type | Description |
|-------|------|-------------|
| `id` | UUID | Clé primaire |
| `radius_session_id` | VARCHAR(64) | Identifiant de session RADIUS |
| `router_id` | UUID | FK vers routers (SET NULL) |
| `user_id` | UUID | FK vers users (SET NULL) |
| `framed_ip_address` | VARCHAR(45) | Adresse IP (IPv4 ou IPv6) |
| `calling_station_id` | VARCHAR(64) | Adresse MAC |
| `event_timestamp` | TIMESTAMPTZ | Horodatage de l'événement |
| `session_start_time` | TIMESTAMPTZ | Début de session |
| `session_stop_time` | TIMESTAMPTZ | Fin de session (nullable) |
| `acct_session_time` | INTEGER | Durée de session en secondes |
| `input_octets` | INTEGER | Octets entrants |
| `output_octets` | INTEGER | Octets sortants |
| `input_gigawords` | INTEGER | Gigawords entrants |
| `output_gigawords` | INTEGER | Gigawords sortants |
| `terminate_cause` | VARCHAR(64) | Cause de terminaison |
| `created_at` | TIMESTAMPTZ | Date de création |
| `updated_at` | TIMESTAMPTZ | Date de dernière modification |

**Contrainte** :
- `UNIQUE (radius_session_id, router_id)`

**Idempotence** : Une session RADIUS correspond à une seule ligne. Les événements Start, Interim-Update et Stop mettent à jour cette ligne.

---

## 4. Flux d'Authentification

### 4.1 Authentification Web (MikroTik Manager)

```
Utilisateur → Interface Web → FastAPI → PostgreSQL (Argon2id) → Session Web
```

1. Utilisateur saisit username/password dans l'interface web
2. FastAPI vérifie le mot de passe avec Argon2id
3. FastAPI vérifie `is_active = true` et `suspended_at IS NULL`
4. FastAPI vérifie les permissions RBAC
5. FastAPI crée une session serveur avec token CSRF
6. Utilisateur accède aux fonctionnalités selon ses permissions

### 4.2 Authentification Réseau (HotSpot)

```
Étudiant → HotSpot HTTPS → MikroTik → FreeRADIUS → FastAPI → PostgreSQL (Argon2id) → Accès Internet
```

1. Étudiant ouvre le portail captif en HTTPS
2. Étudiant saisit username/password
3. MikroTik envoie une demande RADIUS avec PAP
4. FreeRADIUS reçoit et traite la demande
5. Module REST FreeRADIUS appelle l'API interne FastAPI via HTTPS
6. FastAPI récupère le hachage Argon2id dans PostgreSQL
7. FastAPI vérifie le mot de passe avec Argon2id
8. FastAPI vérifie `is_active = true` et `suspended_at IS NULL`
9. FastAPI vérifie la catégorie (student, teacher, staff)
10. FastAPI vérifie l'affectation réseau active
11. FastAPI vérifie les contraintes temporelles de l'affectation
12. FastAPI renvoie une décision d'authentification avec attributs réseau
13. FreeRADIUS répond Access-Accept ou Access-Reject au MikroTik
14. MikroTik applique les attributs (débit, timeout) et autorise l'accès

---

## 5. Flux Accounting

### 5.1 Événements RADIUS

**Start** : Création d'une nouvelle ligne dans `radius_accounting`.

**Interim-Update** : Mise à jour des compteurs d'octets et de la durée.

**Stop** : Mise à jour de `session_stop_time`, `acct_session_time` et `terminate_cause`.

### 5.2 Idempotence

- La clé d'idempotence est `(radius_session_id, router_id)`.
- Les événements reçus dans le désordre sont gérés : un événement Stop ne peut pas être écrasé par un ancien Interim-Update.
- L'identité NAS (routeur) est conservée même après suppression du routeur (SET NULL sur FK).

---

## 6. Sécurité

### 6.1 Hachage des Mots de Passe

- **Algorithme** : Argon2id (Type.ID)
- **Paramètres** : time_cost=3, memory_cost=65536, parallelism=2
- **Incompatibilité** : Argon2id ne permet pas de calculer CHAP/MS-CHAP
- **Solution** : PAP via HTTPS + FreeRADIUS REST

### 6.2 Transport Sécurisé

- **HotSpot** : HTTPS obligatoire (certificat valide)
- **FreeRADIUS → FastAPI** : HTTPS obligatoire
- **MikroTik → FreeRADIUS** : RadSec ou tunnel VPN

### 6.3 Authentification Interne

- **API Key** : Stockée dans variable d'environnement `INTERNAL_API_KEY`
- **Rotation** : Possible via modification de la variable d'environnement
- **Header** : `X-Internal-API-Key: <secret>`
- **IP Whitelist** : Variable d'environnement `ALLOWED_ROUTER_IPS`

### 6.4 Journalisation

- **Sans secrets** : Aucun mot de passe dans les logs
- **Sanitisation** : Mot de passe remplacé par `***`
- **Événements** : Authentifications, accounting, erreurs

### 6.5 Rate Limiting

- **Endpoint spécifique** : Rate limiting séparé pour `/internal/radius/*`
- **Par routeur** : Basé sur `X-Router-IP`
- **Limite** : Configurable via `INTERNAL_RADIUS_RATE_LIMIT`

---

## 7. Cohérence des Comptes

### 7.1 Règles de Statut

| Condition | Résultat |
|-----------|----------|
| `is_active = false` | Aucune authentification possible |
| `suspended_at IS NOT NULL` | Aucune authentification possible |
| `is_active = true AND suspended_at IS NULL` | Authentification possible |

### 7.2 Suspension

- Définit `suspended_at` à la date courante
- Révocation automatique des sessions web actives
- Refus des nouvelles authentifications web et réseau

### 7.3 Réactivation

- Définit `suspended_at` à NULL
- Nouvelles sessions autorisées
- Sessions existantes non affectées

---

## 8. Séparation des Autorisations

### 8.1 Rôles RBAC (Administration)

| Rôle | Permissions | Utilisation |
|------|-------------|-------------|
| `admin` | 19 permissions (accès total) | Administration de l'application |
| `operator` | 8 permissions (gestion routeurs) | Opérateur réseau |
| `reader` | 5 permissions (lecture seule) | Lecture seule |

### 8.2 Catégories Utilisateur (Réseau)

| Catégorie | Accès réseau | Utilisation |
|-----------|--------------|-------------|
| `student` | Oui (avec affectation) | Étudiants |
| `teacher` | Oui (avec affectation) | Enseignants |
| `staff` | Oui (avec affectation) | Personnel |
| `administrator` | Non (administration uniquement) | Administrateurs applicatifs |
| `none` | Non | Comptes sans catégorie définie |

**Règle** : Un étudiant ne devient jamais administrateur simplement parce qu'il possède une identité centralisée.

---

## 9. Migration et Downgrade

### 9.1 Migration 0003_identity_extension

**Étapes** :
1. Installation de l'extension `btree_gist`
2. Ajout des champs `category`, `matricule`, `suspended_at` à `users`
3. Catégorisation des comptes existants (`admin.mikrotik` → `administrator`)
4. Création de `network_access_profiles`
5. Création de `user_network_assignments` avec contrainte d'exclusion
6. Création de `radius_accounting`

**Préserve** : Les comptes et rôles RBAC existants.

### 9.2 Downgrade

**Étapes** :
1. Suppression de `radius_accounting`
2. Suppression de `user_network_assignments`
3. Suppression de `network_access_profiles`
4. Suppression des champs de `users`
5. Optionnel : Suppression de `btree_gist`

**Préserve** : Les comptes et rôles RBAC existants.

---

## 10. Points d'Attention

### 10.1 Contrainte d'Exclusion

La contrainte d'exclusion sur `user_network_assignments` ne s'applique qu'aux affectations actives (`is_active = true`). Les affectations désactivées ne bloquent pas une nouvelle affectation.

### 10.2 Accounting

- La clé d'idempotence conserve une identité NAS stable même après suppression du routeur.
- Les événements reçus dans le désordre sont gérés correctement.
- Un événement Stop ne peut pas être écrasé par un ancien Interim-Update.

### 10.3 Version RouterOS

La compatibilité RadSec doit être vérifiée pour RouterOS 6.49.19 avant le déploiement en production.

---

## 11. Limitations Actuelles

- FreeRADIUS non installé et configuré (à faire dans une phase ultérieure)
- Tests d'intégration avec FreeRADIUS non effectués
- Tests sur routeur physique non effectués
- HTTPS sur HotSpot non configuré
- RadSec ou tunnel VPN non configuré

---

## 12. État de l'Implémentation

### Implémenté (Phase 2D.2)

- ✅ Modèles Python pour les nouvelles tables
- ✅ Schemas Pydantic pour les nouvelles entités
- ✅ Services pour les profils réseau
- ✅ Endpoints API internes RADIUS
- ✅ Migration Alembic 0003_identity_extension (générée, non appliquée)
- ✅ Tests unitaires pour les nouvelles fonctionnalités
- ✅ Tests backend existants passent (34/34)

### Non Implémenté (Phases ultérieures)

- ❌ Installation et configuration FreeRADIUS
- ❌ Configuration du module REST FreeRADIUS
- ❌ Tests d'intégration avec FreeRADIUS
- ❌ Configuration HTTPS HotSpot
- ❌ Configuration RadSec ou tunnel VPN
- ❌ Tests sur routeur physique

---

**Rédigé par** : Cascade (Assistant IA)  
**Date** : 7 décembre 2026  
**Version** : 1.0
