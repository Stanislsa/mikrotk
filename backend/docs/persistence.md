# Socle de persistance Phase 2B.1

Le schéma initial contient uniquement utilisateurs, rôles, permissions, associations RBAC et sessions serveur. Les identifiants sont des UUID; les dates sont horodatées avec fuseau; les suppressions en cascade ne concernent que les associations et sessions appartenant à l'utilisateur ou rôle supprimé. Les jetons de session ne sont jamais conservés en clair. Le mot de passe est un hash Argon2id.

## Configuration

Copier `.env.example` vers `.env` puis définir les valeurs localement. En HTTP local, `SESSION_COOKIE_SECURE=false` est nécessaire pour que le navigateur renvoie le cookie; en production HTTPS, `APP_ENV=production` impose `SESSION_COOKIE_SECURE=true`. `TEST_DATABASE_URL` doit cibler une base dédiée distincte. Les tests d'intégration sont désactivés si cette variable manque.

La configuration par défaut lit le `.env` situé dans `backend/`, quel que soit le répertoire courant. Les URL ne sont jamais journalisées.

## Migration manuelle

La révision `0001_identity` est appliquée à `mikrotik_manager_test`, vérifiée en lecture seule pendant la Phase 2B.2. Elle n'a pas été appliquée à la base applicative `mikrotik_manager`. Vérifier le SQL produit avec:

```powershell
cd backend
python -m alembic upgrade head --sql
```

Après vérification de l'environnement, de la cible et du contenu réel par l'administrateur, l'application manuelle peut se faire avec `python -m alembic upgrade head`. Ne jamais exécuter cette commande sans sauvegarde et validation de la base cible. Le downgrade supprime les six tables de cette phase; il est fourni pour la traçabilité Alembic et n'est pas une procédure de retour recommandée sur des données utiles.

## Frontières

L'endpoint health rapporte uniquement l'état du processus, sans sonder PostgreSQL. Les endpoints d'authentification et de gestion des utilisateurs sont décrits dans [authentication.md](authentication.md). Les modules métier MikroTik restent absents; les permissions associées ne créent pas de fonctionnalités métier par elles-mêmes.
