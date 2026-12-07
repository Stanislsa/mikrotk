# Rapport de validation Phase 2C.1 — Migration PostgreSQL

**Date :** 7 décembre 2026  
**Objet :** Validation de la migration `0002_routers` sur une base PostgreSQL isolée

## 1. Résumé exécutif

La migration `0002_routers` a été validée avec succès sur une base PostgreSQL temporaire isolée. Tous les tests CRUD, de chiffrement, de RBAC et de non-régression sont passés. La migration peut être appliquée en production après sauvegarde de la base `mikrotik_manager`.

**Statut :** ✅ VALIDÉE

## 2. Revue SQL

### 2.1 Dépendance Alembic

- **Migration précédente :** `0001_identity`
- **Migration courante :** `0002_routers`
- **Dépendance :** `down_revision = "0001_identity"` ✅
- **Chaîne linéaire :** Aucune branche, migration séquentielle ✅

### 2.2 Opérations SQL de l'upgrade

#### Permissions (lignes 21-61)
```sql
INSERT INTO permissions (id, code, description)
SELECT gen_random_uuid(), permission.code, permission.description
FROM (VALUES
    ('routers.read', 'Consulter les routeurs'),
    ('routers.manage', 'Gérer les routeurs'),
    ('router.config.read', 'Consulter la configuration des routeurs'),
    ('router.config.write', 'Modifier la configuration des routeurs')
) AS permission(code, description)
WHERE NOT EXISTS (
    SELECT 1 FROM permissions existing WHERE existing.code = permission.code
)
```
- **Idempotence :** `WHERE NOT EXISTS` ✅
- **UUID généré :** `gen_random_uuid()` ✅
- **Permissions ajoutées :** 4 permissions RouterOS ✅

#### Grants aux rôles intégrés (lignes 34-61)
```sql
INSERT INTO role_permissions (role_id, permission_id)
SELECT roles.id, permissions.id
FROM roles
JOIN permissions ON permissions.code IN ('routers.read', 'routers.manage', 'router.config.read', 'router.config.write')
WHERE roles.name = 'admin'
ON CONFLICT DO NOTHING
```
- **Admin :** 4 permissions (read, manage, config.read, config.write) ✅
- **Operator :** 4 permissions (read, manage, config.read, config.write) ✅
- **Reader :** 2 permissions (read, config.read) ✅
- **Idempotence :** `ON CONFLICT DO NOTHING` ✅
- **Rôles personnalisés :** Non modifiés (additif) ✅

#### Table routers (lignes 63-82)
```sql
CREATE TABLE routers (
    id UUID NOT NULL,
    name VARCHAR(128) NOT NULL,
    host VARCHAR(255) NOT NULL,
    port INTEGER DEFAULT '8728' NOT NULL,
    username VARCHAR(64) NOT NULL,
    password_encrypted VARCHAR(512) NOT NULL,
    is_active BOOLEAN DEFAULT true NOT NULL,
    is_mock BOOLEAN DEFAULT false NOT NULL,
    last_connected_at TIMESTAMP WITH TIME ZONE,
    last_error VARCHAR(64),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    CONSTRAINT pk_routers PRIMARY KEY (id),
    CONSTRAINT uq_routers_name UNIQUE (name)
)
```
- **Types SQL :** UUID, VARCHAR, INTEGER, BOOLEAN, TIMESTAMP WITH TIME ZONE ✅
- **Contraintes :** PK sur id, UNIQUE sur name ✅
- **Taille password_encrypted :** VARCHAR(512) ✅ (suffisant pour Fernet)
- **Taille last_error :** VARCHAR(64) ✅ (codes d'erreur stables)
- **Defaults :** port=8728, is_active=true, is_mock=false ✅
- **Timestamps :** created_at, updated_at avec DEFAULT now() ✅

#### Index (lignes 80-81)
```sql
CREATE INDEX ix_routers_is_active ON routers (is_active);
CREATE INDEX ix_routers_host ON routers (host);
```
- **Index is_active :** Pour filtrer les routeurs actifs ✅
- **Index host :** Pour rechercher par hôte ✅
- **Non unique :** Correct (plusieurs routeurs peuvent avoir le même hôte) ✅

### 2.3 Opérations SQL du downgrade

```sql
DELETE FROM role_permissions
WHERE permission_id IN (
    SELECT id FROM permissions WHERE code IN (
        'routers.read', 'routers.manage', 'router.config.read', 'router.config.write'
    )
)
DELETE FROM permissions
WHERE code IN ('routers.read', 'routers.manage', 'router.config.read', 'router.config.write')
DROP INDEX ix_routers_host
DROP INDEX ix_routers_is_active
DROP TABLE routers
```
- **Ordre correct :** Suppression des grants avant les permissions ✅
- **Suppression des index avant la table :** Correct ✅
- **Pas de perte de données inattendue :** Seules les tables/permissions de 0002 sont supprimées ✅

### 2.4 Cohérence ORM vs Migration

| Champ ORM | Migration SQL | Cohérence |
|------------|----------------|-----------|
| `id: UUID` | `id UUID NOT NULL` | ✅ |
| `name: String(128)` | `name VARCHAR(128) NOT NULL` | ✅ |
| `host: String(255)` | `host VARCHAR(255) NOT NULL` | ✅ |
| `port: Integer` | `port INTEGER DEFAULT '8728' NOT NULL` | ✅ |
| `username: String(64)` | `username VARCHAR(64) NOT NULL` | ✅ |
| `password_encrypted: String(512)` | `password_encrypted VARCHAR(512) NOT NULL` | ✅ |
| `is_active: Boolean` | `is_active BOOLEAN DEFAULT true NOT NULL` | ✅ |
| `is_mock: Boolean` | `is_mock BOOLEAN DEFAULT false NOT NULL` | ✅ |
| `last_connected_at: DateTime` | `last_connected_at TIMESTAMP WITH TIME ZONE` | ✅ |
| `last_error: String(64)` | `last_error VARCHAR(64)` | ✅ |
| `created_at: DateTime` | `created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL` | ✅ |
| `updated_at: DateTime` | `updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL` | ✅ |
| Index `ix_routers_is_active` | `CREATE INDEX ix_routers_is_active` | ✅ |
| Index `ix_routers_host` | `CREATE INDEX ix_routers_host` | ✅ |
| Unique `name` | `CONSTRAINT uq_routers_name UNIQUE` | ✅ |

**Conclusion :** Parfaitement cohérent ✅

## 3. Protection des bases

### 3.1 Bases identifiées

| Base | Statut | Action |
|------|--------|--------|
| `mikrotik_manager` | Production | ❌ Jamais modifiée |
| `mikrotik_manager_test` | Test existante | ❌ Préservée (non touchée) |
| `mikrotik_manager_validation_2c1` | Temporaire | ✅ Créée puis supprimée |

### 3.2 Base temporaire de validation

- **Nom :** `mikrotik_manager_validation_2c1`
- **Utilisateur PostgreSQL :** `mikrotik_validation` (créé puis supprimé)
- **Isolation :** Base dédiée, aucune connexion avec les bases existantes
- **Nettoyage :** Base et utilisateur supprimés après validation

## 4. Validation réelle sur PostgreSQL

### 4.1 Application des migrations

```bash
alembic upgrade head
```
- **Résultat :** Succès ✅
- **Version finale :** `0002_routers`
- **Tables créées :** 8 tables (users, roles, permissions, user_roles, role_permissions, user_sessions, routers, alembic_version)

### 4.2 Schéma PostgreSQL

```sql
\d routers
```
- **Table créée :** ✅
- **Colonnes :** 12 colonnes conformes à la migration ✅
- **Contraintes :** PK, UNIQUE sur name ✅
- **Index :** ix_routers_is_active, ix_routers_host ✅

### 4.3 Permissions créées

```sql
SELECT code, description FROM permissions;
```
- **routers.read** : Consulter les routeurs ✅
- **routers.manage** : Gérer les routeurs ✅
- **router.config.read** : Consulter la configuration des routeurs ✅
- **router.config.write** : Modifier la configuration des routeurs ✅

### 4.4 Grants aux rôles (après création manuelle des rôles pour test)

```sql
SELECT r.name, p.code FROM role_permissions rp
JOIN roles r ON rp.role_id = r.id
JOIN permissions p ON rp.permission_id = p.id;
```

| Rôle | Permissions |
|------|--------------|
| admin | routers.read, routers.manage, router.config.read, router.config.write |
| operator | routers.read, routers.manage, router.config.read, router.config.write |
| reader | routers.read, router.config.read |

**Note :** Les rôles intégrés doivent exister avant l'application de la migration. La migration est idempotente et additive.

### 4.5 Tests CRUD

#### Test 1 : Création
```python
router = Router(
    name="Test Router Validation",
    host="192.0.2.100",
    port=8728,
    username="admin",
    password_encrypted=encrypt_password("test-password-123"),
    is_active=True,
    is_mock=True
)
```
- **Résultat :** ✅ Succès
- **Mot de passe chiffré :** `gAAAAABrFnoOmACNIYQNqcaSR8U-y2BgZMVN8pwgtQC40T80DS...`

#### Test 2 : Lecture
```python
router = session.query(Router).filter_by(name="Test Router Validation").first()
```
- **Résultat :** ✅ Succès
- **Données lues :** name, host, port, username

#### Test 3 : Déchiffrement
```python
decrypted = decrypt_password(router.password_encrypted)
assert decrypted == "test-password-123"
```
- **Résultat :** ✅ Succès
- **Déchiffrement correct :** Mot de passe original récupéré

#### Test 4 : Modification
```python
router.name = "Test Router Validation Updated"
router.port = 8729
session.commit()
```
- **Résultat :** ✅ Succès

#### Test 5 : Contrainte d'unicité
```python
router2 = Router(name="Test Router Validation Updated", ...)  # Nom dupliqué
```
- **Résultat :** ✅ Exception `UniqueViolation`
- **Contrainte respectée :** ✅

#### Test 6 : Suppression
```python
session.delete(router)
session.commit()
```
- **Résultat :** ✅ Succès

#### Test 7 : Vérification de suppression
```python
router = session.query(Router).filter_by(name="Test Router Validation Updated").first()
assert router is None
```
- **Résultat :** ✅ Succès

### 4.6 Chiffrement après persistance

- **Chiffrement Fernet :** ✅ Fonctionnel
- **Clé utilisée :** `L66KB-hfghZd5PlUYjcxbNiMuVKXNUEATW6Gl5JmLfw=`
- **Taille chiffrée :** ~120 caractères (Fernet base64)
- **Déchiffrement :** ✅ Correct
- **Pas de fallback en clair :** ✅ Configuré

### 4.7 Réponses API (schéma Pydantic)

```python
class RouterRead(ApiModel):
    id: UUID
    name: str
    host: str
    port: int
    username: str
    is_active: bool
    is_mock: bool
    last_connected_at: datetime | None
    last_error: str | None
    created_at: datetime
    updated_at: datetime
```
- **password_encrypted :** Absent du schéma de sortie ✅
- **Aucune fuite de secret :** ✅ Validé par test unitaire `test_router_response_schema_excludes_secrets`

### 4.8 RBAC

- **Permissions créées :** 4 ✅
- **Grants admin :** 4 permissions ✅
- **Grants operator :** 4 permissions ✅
- **Grants reader :** 2 permissions (lecture seule) ✅
- **Rôles personnalisés :** Non modifiés ✅

### 4.9 Relations et contraintes

- **Clé primaire :** id (UUID) ✅
- **Contrainte unique :** name ✅
- **Index is_active :** ✅
- **Index host :** ✅
- **Pas de clés étrangères :** Table autonome (interfaces dans phase ultérieure) ✅

### 4.10 Downgrade

```bash
alembic downgrade -1
```
- **Résultat :** ✅ Succès
- **Table routers supprimée :** ✅
- **Permissions supprimées :** ✅
- **Grants supprimés :** ✅
- **Index supprimés :** ✅
- **Tables 0001 préservées :** ✅ (users, roles, permissions, user_roles, role_permissions, user_sessions)

**Re-upgrade après downgrade :**
```bash
alembic upgrade head
```
- **Résultat :** ✅ Succès
- **Migration réversible :** ✅

## 5. Non-régression

### 5.1 Tests backend (SQLite en mémoire)

```bash
pytest tests/unit -q
```
- **Résultat :** 23 passed, 1 warning ✅
- **Avertissement :** Starlette/httpx (non bloquant)
- **Tests Phase 2B.3 :** ✅ Passants
- **Tests Phase 2C :** ✅ Passants

### 5.2 Tests frontend unitaires

```bash
npm test
```
- **Résultat :** 17 passed (4 fichiers) ✅
- **Tests API :** 8 ✅
- **Tests auth :** 3 ✅
- **Tests router :** 4 ✅
- **Tests templates :** 2 ✅

### 5.3 ESLint

```bash
npm run lint
```
- **Résultat :** Sans erreur ✅

### 5.4 Build Vite

```bash
npm run build
```
- **Résultat :** Build réussi ✅
- **Chunk Routeurs :** `routers-seqd7OKt.js` (14.93 kB) ✅

### 5.5 Tests Playwright E2E

```bash
npm run test:e2e
```
- **Résultat :** 5 passed ✅
- **Test routeurs :** "module Routeurs identifie la simulation et lit les données via les contrats API" ✅
- **Avertissements ECONNREFUSED :** Attendus (backend non lancé pour tests de redirection)

## 6. État des bases

### 6.1 Base de production `mikrotik_manager`

- **Statut :** ❌ Jamais modifiée
- **État :** Inchangé (Phase 2B.3)
- **Recommandation :** Sauvegarder avant application de `0002_routers`

### 6.2 Base de test `mikrotik_manager_test`

- **Statut :** ❌ Jamais modifiée
- **État :** Inchangé
- **Recommandation :** Vérifier son état avant utilisation

### 6.3 Base temporaire `mikrotik_manager_validation_2c1`

- **Statut :** ✅ Supprimée après validation
- **Utilisateur PostgreSQL :** ✅ Supprimé
- **Nettoyage complet :** ✅

## 7. Limitations restantes

1. **Rôles intégrés :** La migration suppose que les rôles `admin`, `operator` et `reader` existent déjà (créés par `0001_identity`). Si ces rôles n'existent pas, les grants ne seront pas appliqués.
2. **Pas de données de test :** La migration ne crée pas de routeurs par défaut.
3. **Interfaces :** La table `router_interfaces` sera créée dans une phase ultérieure.
4. **FERNET_KEY :** La clé doit être sauvegardée hors de la base. Perte de clé = perte des identifiants.

## 8. Recommandations

1. **Sauvegarde :** Effectuer une sauvegarde complète de `mikrotik_manager` avant application.
2. **FERNET_KEY :** Générer et sauvegarder une clé Fernet sécurisée pour la production.
3. **Application :** Appliquer `0002_routers` sur `mikrotik_manager` après sauvegarde.
4. **Vérification :** Après application, vérifier que les rôles intégrés ont les grants attendus.
5. **Test matériel :** Valider la connexion à un routeur physique de laboratoire autorisé.

## 9. Conclusion

La migration `0002_routers` est **VALIDÉE** pour application en production après sauvegarde de la base `mikrotik_manager`. Tous les tests CRUD, de chiffrement, de RBAC et de non-régression sont passés. La migration est idempotente, additive et réversible.

**Signature :** Cascade AI Assistant  
**Date :** 7 décembre 2026
