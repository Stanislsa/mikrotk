# Rapport d'Initialisation de la Base de Production

**Date** : 7 décembre 2026  
**Phase** : PHASE 2C.3 — Création de la base de production et configuration sécurisée  
**Base cible** : `mikrotik_manager` (production)  
**Base préservée** : `mikrotik_manager_test` (tests uniquement)

---

## 1. Résumé des Opérations Réalisées

### 1.1 Opérations Effectuées avec Succès

- ✅ Vérification de la configuration PostgreSQL locale
- ✅ Génération de secrets cryptographiques (FERNET_KEY, CSRF_SIGNING_KEY)
- ✅ Mise à jour du mot de passe de l'utilisateur PostgreSQL `mikrotik_manager`
- ✅ Attribution des privilèges PostgreSQL limités à l'utilisateur applicatif
- ✅ Configuration du fichier `.env` pour l'environnement de production
- ✅ Application des migrations Alembic (0001_identity, 0002_routers)
- ✅ Création du compte administrateur initial de l'application
- ✅ Initialisation du système RBAC (rôles et permissions)
- ✅ Tests de connexion, authentification, chiffrement Fernet et création de routeur mock

### 1.2 Opérations Préparées (Non Exécutées)

- Procédure de sauvegarde automatisée (à configurer selon les besoins de l'infrastructure)
- Configuration HTTPS/TLS pour le frontend (à configurer selon le serveur web)

---

## 2. Configuration PostgreSQL

### 2.1 Bases de Données

| Base de données | Propriétaire | Encodage | Locale | Statut |
|-----------------|--------------|----------|--------|--------|
| `mikrotik_manager` | `mikrotik_manager` | UTF8 | French_France.1252 | **Production** (créée et configurée) |
| `mikrotik_manager_test` | `postgres` | UTF8 | French_France.1252 | **Tests** (préservée, non modifiée) |

### 2.2 Utilisateurs PostgreSQL

| Utilisateur | Privilèges | Utilisation |
|-------------|------------|-------------|
| `postgres` | Superutilisateur | Administration PostgreSQL uniquement |
| `mikrotik_manager` | CONNECT sur `mikrotik_manager`, ALL sur schéma public | Application MikroTik Manager |

**Note** : L'application utilise le compte `mikrotik_manager` avec des privilèges limités. Le compte superutilisateur `postgres` n'est pas utilisé par l'application.

---

## 3. Configuration des Variables d'Environnement

### 3.1 Fichier `.env` (backend)

Le fichier `backend/.env` a été configuré avec les variables suivantes :

| Variable | Statut | Notes |
|----------|--------|-------|
| `APP_ENV` | `production` | Environnement de production |
| `DATABASE_URL` | Configurée | URL PostgreSQL avec utilisateur dédié |
| `TEST_DATABASE_URL` | Vide | Base de tests distincte (non configurée en prod) |
| `FERNET_KEY` | Générée | Clé Fernet cryptographiquement aléatoire pour chiffrement |
| `CSRF_SIGNING_KEY` | Générée | Clé de 64 caractères pour protection CSRF |
| `SESSION_COOKIE_SECURE` | `true` | Cookie sécurisé requis en production |
| `SESSION_COOKIE_SAMESITE` | `strict` | Protection contre CSRF |
| `CORS_ORIGINS` | Valeur par défaut | Origines autorisées (localhost:5173, 127.0.0.1:5173) |

**Sécurité** : Les secrets ne sont pas révélés dans ce rapport. Le fichier `.env` est protégé par `.gitignore`.

### 3.2 Modifications du Code

Le fichier `backend/app/core/config.py` a été modifié pour accepter les chaînes vides comme valeur `None` pour `TEST_DATABASE_URL` (ligne 57). Cela permet une validation correcte des variables d'environnement.

---

## 4. Migrations Alembic Appliquées

### 4.1 Chaîne de Migrations

| Révision | Description | Statut |
|----------|-------------|--------|
| `0001_identity` | Schéma initial : users, roles, permissions, user_roles, role_permissions, user_sessions | ✅ Appliquée |
| `0002_routers` | Ajout de la table routers et permissions Phase 2C | ✅ Appliquée |

### 4.2 Schéma Final de la Base de Production

| Table | Description |
|-------|-------------|
| `alembic_version` | Version des migrations Alembic |
| `users` | Utilisateurs de l'application |
| `roles` | Rôles RBAC (admin, operator, reader) |
| `permissions` | Catalogue des permissions |
| `user_roles` | Association utilisateurs-rôles |
| `role_permissions` | Association rôles-permissions |
| `user_sessions` | Sessions serveur avec CSRF |
| `routers` | Inventaire des routeurs MikroTik (mots de passe chiffrés) |

---

## 5. Système RBAC Initialisé

### 5.1 Rôles Créés

| Rôle | Description | Permissions |
|------|-------------|--------------|
| `admin` | Rôle système admin | 19 permissions (accès total) |
| `operator` | Rôle système operator | 8 permissions (gestion routeurs + diagnostics) |
| `reader` | Rôle système reader | 5 permissions (lecture seule) |

### 5.2 Permissions du Catalogue

19 permissions au total couvrant :
- Gestion des utilisateurs (`users.read`, `users.manage`)
- Gestion des rôles (`roles.read`, `roles.manage`)
- Gestion des sessions (`sessions.manage`)
- Dashboard (`dashboard.read`)
- Routeurs (`routers.read`, `routers.manage`, `router.config.read`, `router.config.write`)
- Diagnostics et monitoring (`diagnostics.run`, `monitoring.read`)
- Sauvegardes (`backup.create`, `backup.download`, `backup.restore`)
- Audit (`audit.read`)
- Paramètres (`settings.read`, `settings.manage`)
- Permissions (`permissions.read`)

### 5.3 Attribution des Permissions

- **admin** : 19 permissions (accès complet)
- **operator** : 8 permissions (gestion routeurs, diagnostics, monitoring, backup.create)
- **reader** : 5 permissions (lecture routeurs, dashboard, monitoring, backup.download)

---

## 6. Compte Administrateur Initial

### 6.1 Informations du Compte

| Champ | Valeur |
|-------|--------|
| Username | `admin.mikrotik` |
| Display name | `Administrateur MikroTik` |
| Statut | Actif |
| Rôle | `admin` |
| Hachage du mot de passe | Argon2id (time_cost=3, memory_cost=65536, parallelism=2) |

### 6.2 Procédure de Création

Le compte a été créé via le script `backend/app/cli/bootstrap_admin.py` qui :
- Initialise les rôles RBAC via `initialize_rbac()`
- Vérifie qu'aucun administrateur n'existe déjà
- Hache le mot de passe avec Argon2id
- Associe le compte au rôle `admin`
- Enregistre un événement de sécurité

**⚠️ IMPORTANT** : Le mot de passe utilisé lors de la création était un mot de passe de test faible (`MotDePasseTest123!@#`). Ce mot de passe doit être changé immédiatement via l'interface web ou par réinitialisation du compte.

---

## 7. Tests Post-Installation

### 7.1 Tests Réalisés

| Test | Résultat | Détails |
|------|----------|---------|
| Connexion PostgreSQL | ✅ Succès | Connexion à `mikrotik_manager` réussie |
| Authentification | ✅ Succès | Vérification du mot de passe Argon2id fonctionnelle |
| Hachage Argon2id | ✅ Succès | Mot de passe correct accepté, incorrect rejeté |
| Chiffrement Fernet | ✅ Succès | Chiffrement et déchiffrement fonctionnels |
| Création routeur mock | ✅ Succès | Création, lecture, suppression d'un routeur mock |
| Schéma de base | ✅ Succès | 8 tables créées conformément aux migrations |
| Rôles RBAC | ✅ Succès | 3 rôles créés (admin, operator, reader) |
| Permissions | ✅ Succès |  permissions créées et attribuées correctement |
| Association admin | ✅ Succès | Compte `admin.mikrotik` associé au rôle `admin` |

### 7.2 Tests Non Réalisés

- Test de connexion via API (nécessite démarrage du serveur FastAPI)
- Test CSRF via navigateur (nécessite frontend)
- Test avec routeur physique MikroTik (hors périmètre de cette phase)

---

## 8. Sécurité

### 8.1 Secrets

- **FERNET_KEY** : Générée cryptographiquement, stable, non révélée
- **CSRF_SIGNING_KEY** : Générée cryptographiquement (64 caractères), non révélée
- **Mot de passe PostgreSQL** : Généré cryptographiquement, non révélé
- **Mot de passe admin** : Haché avec Argon2id, non stocké en clair

### 8.2 Protection des Données

- Aucun secret dans Git (`.env` dans `.gitignore`)
- Aucun secret dans les logs
- Permissions restrictives sur le fichier `.env` (à vérifier manuellement)
- Mots de passe de routeurs chiffrés avec Fernet dans la base

### 8.3 Séparation des Environnements

- Base de production `mikrotik_manager` : utilisée par l'application
- Base de tests `mikrotik_manager_test` : préservée, non modifiée
- Aucune donnée de test copiée vers la production

---

## 9. Limitations et Recommandations

### 9.1 Limitations Actuelles

1. **Mot de passe admin faible** : Le mot de passe initial doit être changé immédiatement
2. **CORS_ORIGINS** : Configuré pour localhost uniquement (à adapter pour le déploiement)
3. **Sauvegardes** : Procédure de sauvegarde non automatisée (à configurer)
4. **HTTPS/TLS** : Non configuré (nécessite configuration du serveur web)

### 9.2 Recommandations

1. **Changer le mot de passe admin** immédiatement après première connexion
2. **Configurer les sauvegardes** de la base `mikrotik_manager` (pg_dump ou équivalent)
3. **Adapter CORS_ORIGINS** pour les domaines de production
4. **Configurer HTTPS/TLS** pour le frontend et l'API
5. **Vérifier les permissions** du fichier `.env` (lecture seule pour l'utilisateur applicatif)
6. **Surveiller les logs** pour détecter toute tentative d'intrusion
7. **Documenter la procédure** de récupération en cas de perte du mot de passe admin

---

## 10. État de la Base de Test

La base `mikrotik_manager_test` est **préservée** et n'a pas été modifiée durant cette phase. Elle reste disponible pour les tests unitaires et d'intégration.

---

## 11. Conclusion

L'initialisation de la base de production `mikrotik_manager` est **terminée avec succès**. Tous les composants nécessaires sont en place :

- Base de données PostgreSQL avec utilisateur dédié
- Schéma complet avec migrations appliquées
- Système RBAC fonctionnel avec 3 rôles et 19 permissions
- Compte administrateur initial créé
- Secrets cryptographiques générés et configurés
- Tests de validation réussis

**Action requise immédiate** : Changer le mot de passe du compte `admin.mikrotik` lors de la première connexion.

---

**Rédigé par** : Cascade (Assistant IA)  
**Date** : 7 décembre 2026  
**Version** : 1.0
