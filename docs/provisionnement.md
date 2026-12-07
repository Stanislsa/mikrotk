# Procédure de provisionnement applicatif

## Prérequis

- PostgreSQL installé et fonctionnel
- Python 3.14.6
- Node.js 22.12.0
- npm 10.9.0
- Accès administrateur PostgreSQL

## Variables d'environnement

Créer un fichier `.env` dans le répertoire `backend/` avec les variables suivantes :

```bash
APP_ENV=production
DATABASE_URL=postgresql+psycopg://mikrotik_manager:change-me@127.0.0.1:5432/mikrotik_manager
TEST_DATABASE_URL=postgresql+psycopg://mikrotik_manager:change-me@127.0.0.1:5432/mikrotik_manager_test
CORS_ORIGINS=["https://votre-domaine.com"]
SESSION_COOKIE_NAME=mikrotik_session
SESSION_COOKIE_SECURE=true
SESSION_COOKIE_SAMESITE=strict
SESSION_TTL_MINUTES=60
CSRF_SIGNING_KEY=votre-clé-signature-csrf-32-caractères-minimum
LOGIN_ATTEMPTS_PER_IDENTITY=5
LOGIN_ATTEMPTS_PER_IP=20
LOGIN_RATE_WINDOW_SECONDS=900
```

## Étape 1 : Vérification des prérequis PostgreSQL

Vérifier que PostgreSQL est en cours d'exécution :

```bash
# Windows (PowerShell)
pg_isready -h 127.0.0.1 -p 5432
```

## Étape 2 : Création de la base de données applicative

**IMPORTANT :** Cette opération ne doit être effectuée que sur une nouvelle installation.

Se connecter à PostgreSQL en tant que superutilisateur (`postgres`) :

```bash
psql -U postgres -h 127.0.0.1
```

Exécuter les commandes SQL suivantes :

```sql
-- Créer l'utilisateur de l'application
CREATE USER mikrotik_manager WITH PASSWORD 'change-me';

-- Créer la base de données
CREATE DATABASE mikrotik_manager OWNER mikrotik_manager;

-- Accorder les privilèges sur le schéma public
GRANT ALL PRIVILEGES ON DATABASE mikrotik_manager TO mikrotik_manager;
\c mikrotik_manager
GRANT ALL ON SCHEMA public TO mikrotik_manager;
GRANT ALL ON ALL TABLES IN SCHEMA public TO mikrotik_manager;
GRANT ALL ON ALL SEQUENCES IN SCHEMA public TO mikrotik_manager;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON TABLES TO mikrotik_manager;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON SEQUENCES TO mikrotik_manager;

-- Quitter
\q
```

## Étape 3 : Vérification de la configuration de connexion

Vérifier que le fichier `.env` contient les bonnes informations pour la base de production :

```bash
DATABASE_URL=postgresql+psycopg://mikrotik_manager:votre-mot-de-passe@127.0.0.1:5432/mikrotik_manager
```

**Contrôle de sécurité :** Vérifier que `DATABASE_URL` et `TEST_DATABASE_URL` pointent vers des bases différentes.

## Étape 4 : Application des migrations

Se positionner dans le répertoire `backend/` :

```bash
cd backend
```

Appliquer les migrations Alembic :

```bash
python -m alembic upgrade head
```

Vérifier que la migration a été appliquée :

```bash
python -m alembic current
```

Résultat attendu : `0001_identity (head)`

## Étape 5 : Vérification du schéma

Vérifier que les tables ont été créées correctement :

```bash
psql -U mikrotik_manager -h 127.0.0.1 -d mikrotik_manager -c "\dt"
```

Tables attendues :
- `users`
- `roles`
- `permissions`
- `user_roles`
- `role_permissions`
- `user_sessions`

## Étape 6 : Bootstrap du premier administrateur

Exécuter le script de bootstrap :

```bash
python -m app.cli.bootstrap_admin
```

Suivre les instructions :
1. Entrer le nom d'utilisateur administrateur
2. Entrer le nom d'affichage
3. Entrer le mot de passe (minimum 14 caractères, 3 catégories)
4. Confirmer le mot de passe

**Règles de mot de passe :**
- Minimum 14 caractères
- Maximum 128 caractères
- Au moins 3 catégories parmi : minuscules, majuscules, chiffres, caractères spéciaux
- Ne doit pas contenir le nom d'utilisateur

## Étape 7 : Vérification de la connexion initiale

Démarrer le serveur backend :

```bash
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Tester la connexion via l'API :

```bash
# Obtenir un jeton CSRF
curl -c cookies.txt -X GET http://127.0.0.1:8000/api/v1/auth/csrf

# Se connecter
curl -b cookies.txt -c cookies.txt -X POST http://127.0.0.1:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -H "X-CSRF-Token: <token-csrf>" \
  -H "Origin: http://localhost:5173" \
  -d '{"username": "admin", "password": "votre-mot-de-passe"}'
```

## Étape 8 : Vérification des permissions et sessions

Vérifier que l'utilisateur admin a les permissions attendues :

```bash
curl -b cookies.txt -X GET http://127.0.0.1:8000/api/v1/auth/me \
  -H "Origin: http://localhost:5173"
```

Vérifier les sessions :

```bash
curl -b cookies.txt -X GET http://127.0.0.1:8000/api/v1/auth/sessions \
  -H "Origin: http://localhost:5173"
```

## Mesures de sécurité

1. **Séparation des environnements :** Toujours vérifier que `DATABASE_URL` et `TEST_DATABASE_URL` pointent vers des bases distinctes.
2. **Mots de passe :** Utiliser des mots de passe forts pour PostgreSQL et l'administrateur.
3. **HTTPS :** En production, `SESSION_COOKIE_SECURE` doit être `true`.
4. **CSRF_SIGNING_KEY :** Utiliser une clé d'au moins 32 caractères générée aléatoirement.
5. **CORS_ORIGINS :** Ne configurer que les origines autorisées.

## Procédure de retour arrière

En cas d'erreur pendant le provisionnement :

### Annuler les migrations

```bash
python -m alembic downgrade base
```

### Supprimer la base de données

```bash
psql -U postgres -h 127.0.0.1
```

```sql
DROP DATABASE mikrotik_manager;
DROP USER mikrotik_manager;
\q
```

### Recréer depuis zéro

Recommencer à partir de l'étape 2.

## Contrôles après provisionnement

- [ ] Base de données créée
- [ ] Utilisateur PostgreSQL créé avec les droits appropriés
- [ ] Migrations appliquées (alembic current = 0001_identity)
- [ ] Tables créées (6 tables)
- [ ] Administrateur initial créé
- [ ] Connexion API fonctionnelle
- [ ] Permissions admin vérifiées
- [ ] Sessions fonctionnelles
- [ ] Cookies sécurisés en production
- [ ] CORS configuré correctement

## Limitations connues

1. **Rate limiting :** La limitation des tentatives de connexion est stockée en mémoire. Elle se réinitialise au redémarrage et n'est pas partagée entre plusieurs processus. Pour une production multi-processus, une solution Redis ou PostgreSQL est recommandée.

2. **Audit logging :** Les événements de sécurité sont journalisés mais non persistés dans une table d'audit dédiée. Cette fonctionnalité sera ajoutée dans une phase ultérieure.

3. **Gestion des rôles :** L'interface d'administration des rôles et permissions n'est pas encore implémentée. Les modifications doivent se faire via la base de données ou des scripts.
