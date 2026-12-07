# Rapport de préparation Phase 2C.2 — Déploiement de la migration en production

**Date :** 7 décembre 2026  
**Objet :** Préparation de l'application contrôlée de la migration `0002_routers` sur `mikrotik_manager`

## 1. Audit de production en lecture seule

### 1.1 Base cible

| Base | Existence | Révision Alembic | État |
|------|-----------|------------------|------|
| `mikrotik_manager` | ❌ N'existe pas | N/A | À créer |
| `mikrotik_manager_test` | ✅ Existe | `0001_identity` | Phase 2B.3 |

**Note importante :** La base de production `mikrotik_manager` n'existe pas encore. La migration sera appliquée sur une nouvelle base ou sur `mikrotik_manager_test` après confirmation de la cible.

### 1.2 État de `mikrotik_manager_test` (référence)

**Tables existantes (7) :**
- `alembic_version` : Suivi des migrations
- `users` : Utilisateurs
- `roles` : Rôles système
- `permissions` : Catalogue des permissions
- `user_roles` : Association utilisateurs-rôles
- `role_permissions` : Association rôles-permissions
- `user_sessions` : Sessions utilisateur

**Révision actuelle :** `0001_identity`

**Permissions existantes (19) :**
- audit.read, backup.create, backup.download, backup.restore
- dashboard.read, diagnostics.run, monitoring.read
- permissions.read, roles.manage, roles.read
- router.config.read, router.config.write, routers.manage, routers.read
- sessions.manage, settings.manage, settings.read
- users.manage, users.read

**Rôles existants (15) :**
- `admin` : Rôle système admin
- `operator` : Rôle système operator
- `reader` : Rôle système reader
- 12 rôles de test (p2b2_*)

**Utilisateurs :** 0

**Compatibilité avec `0002_routers` :** ✅ Compatible (révision `0001_identity` attendue)

## 2. Sauvegarde

### 2.1 Sauvegarde effectuée

- **Fichier :** `infrastructure/backups/mikrotik_manager_test_backup_20261207.sql`
- **Taille :** 15 640 octets
- **Base source :** `mikrotik_manager_test`
- **Date :** 7 décembre 2026

### 2.2 Test de restauration

- **Base temporaire :** `mikrotik_manager_restore_test` (créée puis supprimée)
- **Résultat :** ✅ Restauration réussie
- **Tables restaurées :** 7 tables
- **Données restaurées :**
  - 1 enregistrement alembic_version
  - 19 permissions
  - 44 role_permissions
  - 15 rôles
  - 0 utilisateurs
  - 0 user_roles
  - 0 user_sessions

### 2.3 Secrets et configuration

**À sauvegarder séparément :**
- `FERNET_KEY` : Clé de chiffrement des identifiants RouterOS
- `CSRF_SIGNING_KEY` : Clé de signature CSRF
- Identifiants PostgreSQL (mikrotik_manager)

**Recommandation :** Utiliser un gestionnaire de secrets (Vault, fichier chiffré, variables d'environnement sécurisées).

## 3. Revue de la migration

### 3.1 SQL exact de l'upgrade

```sql
-- Étape 1 : Ajout des permissions RouterOS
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
);

-- Étape 2 : Attribution des permissions au rôle admin
INSERT INTO role_permissions (role_id, permission_id)
SELECT roles.id, permissions.id
FROM roles
JOIN permissions ON permissions.code IN (
    'routers.read', 'routers.manage', 'router.config.read', 'router.config.write'
)
WHERE roles.name = 'admin'
ON CONFLICT DO NOTHING;

-- Étape 3 : Attribution des permissions au rôle operator
INSERT INTO role_permissions (role_id, permission_id)
SELECT roles.id, permissions.id
FROM roles
JOIN permissions ON permissions.code IN (
    'routers.read', 'routers.manage', 'router.config.read', 'router.config.write'
)
WHERE roles.name = 'operator'
ON CONFLICT DO NOTHING;

-- Étape 4 : Attribution des permissions au rôle reader
INSERT INTO role_permissions (role_id, permission_id)
SELECT roles.id, permissions.id
FROM roles
JOIN permissions ON permissions.code IN ('routers.read', 'router.config.read')
WHERE roles.name = 'reader'
ON CONFLICT DO NOTHING;

-- Étape 5 : Création de la table routers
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
);

-- Étape 6 : Création des index
CREATE INDEX ix_routers_is_active ON routers (is_active);
CREATE INDEX ix_routers_host ON routers (host);

-- Étape 7 : Mise à jour de la version Alembic
UPDATE alembic_version SET version_num='0002_routers' WHERE alembic_version.version_num = '0001_identity';
```

### 3.2 Tables concernées

**Tables modifiées :**
- `permissions` : Ajout de 4 permissions (idempotent)
- `role_permissions` : Ajout de 10 grants (idempotent)

**Tables créées :**
- `routers` : Nouvelle table d'inventaire RouterOS

**Tables non modifiées :**
- `users`, `roles`, `user_roles`, `user_sessions`, `alembic_version`

### 3.3 Permissions ajoutées

| Code | Description | Rôles cibles |
|------|-------------|--------------|
| `routers.read` | Consulter les routeurs | admin, operator, reader |
| `routers.manage` | Gérer les routeurs | admin, operator |
| `router.config.read` | Consulter la configuration des routeurs | admin, operator, reader |
| `router.config.write` | Modifier la configuration des routeurs | admin, operator |

**Note :** Les permissions `router.config.read` et `router.config.write` existent déjà dans `mikrotik_manager_test`. La migration est idempotente grâce à `WHERE NOT EXISTS`.

### 3.4 Risques identifiés

| Risque | Probabilité | Impact | Mitigation |
|--------|-------------|--------|------------|
| Échec de connexion PostgreSQL | Faible | Bloquant | Vérifier connexion avant migration |
| Permissions déjà existantes | Moyenne | Nul | Clause `WHERE NOT EXISTS` idempotente |
| Rôles intégrés manquants | Faible | Partiel | Vérifier existence de admin/operator/reader |
| Perte de FERNET_KEY | Faible | Critique | Sauvegarder séparément, tester rotation |
| Conflit de nom de routeur | Faible | Nul | Contrainte unique, erreur explicite |
| Échec de downgrade | Très faible | Critique | Sauvegarde avant migration |
| Espace disque insuffisant | Très faible | Bloquant | Vérifier espace avant migration |

### 3.5 Conséquences d'un échec

**Si la migration échoue à l'étape 1-4 (permissions) :**
- Aucune donnée perdue
- Permissions partiellement ajoutées (idempotent, ré-exécutable)
- Restauration depuis sauvegarde si nécessaire

**Si la migration échoue à l'étape 5-6 (table routers) :**
- Table `routers` peut être partiellement créée
- Index peuvent être manquants
- **Action :** Restaurer depuis sauvegarde

**Si la migration échoue à l'étape 7 (version Alembic) :**
- Schéma correct mais version incorrecte
- **Action :** Mettre à jour manuellement `alembic_version` ou restaurer

### 3.6 Procédure de restauration

**Option 1 : Restauration complète (recommandée)**
```bash
# Arrêter l'application
# Supprimer la base (ou renommer)
DROP DATABASE mikrotik_manager;

# Restaurer depuis sauvegarde
psql -h localhost -U postgres -d mikrotik_manager < backup_file.sql

# Redémarrer l'application
```

**Option 2 : Downgrade Alembic (si seule la migration a échoué)**
```bash
alembic downgrade -1
```
- Supprime la table `routers`
- Supprime les permissions RouterOS
- Supprime les grants
- Retourne à `0001_identity`

**Option 3 : Nettoyage manuel (en dernier recours)**
```sql
DROP INDEX IF EXISTS ix_routers_host;
DROP INDEX IF EXISTS ix_routers_is_active;
DROP TABLE IF EXISTS routers;
DELETE FROM role_permissions WHERE permission_id IN (
    SELECT id FROM permissions WHERE code IN (
        'routers.read', 'routers.manage', 'router.config.read', 'router.config.write'
    )
);
DELETE FROM permissions WHERE code IN (
    'routers.read', 'routers.manage', 'router.config.read', 'router.config.write'
);
UPDATE alembic_version SET version_num='0001_identity';
```

## 4. Pré-requis avant application

### 4.1 Configuration requise

- **FERNET_KEY** : Clé Fernet valide (générée avec `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"`)
- **DATABASE_URL** : URL PostgreSQL valide pour `mikrotik_manager`
- **CSRF_SIGNING_KEY** : Clé de signature CSRF (≥32 caractères en production)

### 4.2 Vérifications

- [ ] Sauvegarde de la base existante effectuée
- [ ] Test de restauration réussi
- [ ] FERNET_KEY sauvegardée séparément
- [ ] CSRF_SIGNING_KEY configuré
- [ ] Espace disque suffisant
- [ ] Connexion PostgreSQL testée
- [ ] Rôles admin/operator/reader existants (ou seront créés par 0001_identity)

### 4.3 Commandes de préparation

```bash
# 1. Générer une clé Fernet (si non existante)
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"

# 2. Sauvegarder la base existante
pg_dump -h localhost -U postgres -d mikrotik_manager > backup_pre_migration.sql

# 3. Vérifier la sauvegarde
# Créer une base temporaire et restaurer
createdb mikrotik_manager_test_restore
psql -h localhost -U postgres -d mikrotik_manager_test_restore < backup_pre_migration.sql
# Vérifier les tables
psql -h localhost -U postgres -d mikrotik_manager_test_restore -c "\dt"
dropdb mikrotik_manager_test_restore
```

## 5. Procédure d'application

### 5.1 Étapes

```bash
# 1. Arrêter l'application (si en cours)
# 2. Configurer les variables d'environnement
export DATABASE_URL="postgresql+psycopg://user:pass@host:5432/mikrotik_manager"
export FERNET_KEY="votre_clé_fernet"
export CSRF_SIGNING_KEY="votre_clé_csrf_32_chars_minimum"

# 3. Appliquer la migration
cd backend
.venv/Scripts/python.exe -m alembic upgrade head

# 4. Vérifier la version
.venv/Scripts/python.exe -m alembic current
# Doit afficher : 0002_routers

# 5. Vérifier le schéma
psql -h localhost -U postgres -d mikrotik_manager -c "\dt"
# Doit afficher 8 tables (incluant routers)

# 6. Vérifier les permissions
psql -h localhost -U postgres -d mikrotik_manager -c "SELECT code FROM permissions WHERE code LIKE 'router%' ORDER BY code;"

# 7. Redémarrer l'application
```

### 5.2 Vérifications post-migration

- [ ] Version Alembic : `0002_routers`
- [ ] Table `routers` présente
- [ ] Index `ix_routers_is_active` présent
- [ ] Index `ix_routers_host` présent
- [ ] 4 permissions RouterOS présentes
- [ ] Grants admin/operator/reader corrects
- [ ] Application démarrée sans erreur
- [ ] Endpoint `/api/v1/routers` accessible
- [ ] Test de création d'un routeur simulé

## 6. Arrêt obligatoire

**⚠️ NE PAS APPLIQUER LA MIGRATION SANS AUTORISATION EXPLICITE**

La base de production `mikrotik_manager` n'existe pas encore. Avant toute application :

1. **Confirmer la base cible :** 
   - Créer une nouvelle base `mikrotik_manager` ?
   - Ou utiliser `mikrotik_manager_test` comme base de production ?

2. **Confirmer les identifiants PostgreSQL :**
   - Utilisateur `mikrotik_manager` à créer ?
   - Mot de passe défini ?

3. **Confirmer la sauvegarde :**
   - Sauvegarde de la base existante effectuée ?
   - Test de restauration réussi ?

4. **Confirmer les secrets :**
   - FERNET_KEY générée et sauvegardée ?
   - CSRF_SIGNING_KEY configuré ?

5. **Autorisation explicite :**
   - L'administrateur doit confirmer l'application de la migration.

## 7. Protection absolue

**INTERDICTIONS :**
- ❌ Supprimer ou détruire la base de production
- ❌ Exécuter un downgrade en production sans sauvegarde
- ❌ Modifier les migrations historiques (`0001_identity`, `0002_routers`)
- ❌ Supprimer des données existantes
- ❌ Modifier les identifiants ou secrets existants sans procédure
- ❌ Appliquer automatiquement les migrations au démarrage sans vérification

**OBLIGATIONS :**
- ✅ Sauvegarder avant toute modification
- ✅ Tester la restauration
- ✅ Documenter chaque étape
- ✅ Obtenir une autorisation explicite
- ✅ Vérifier post-migration
- ✅ Conserver les sauvegardes pendant une période de rétention

## 8. Conclusion

La migration `0002_routers` est prête pour application en production après :

1. Confirmation de la base cible (`mikrotik_manager` à créer ou `mikrotik_manager_test` à utiliser)
2. Configuration des secrets (FERNET_KEY, CSRF_SIGNING_KEY)
3. Création des identifiants PostgreSQL
4. Sauvegarde de la base existante (si applicable)
5. Autorisation explicite de l'administrateur

**Statut :** ⏸️ EN ATTENTE D'AUTORISATION

**Signature :** Cascade AI Assistant  
**Date :** 7 décembre 2026
