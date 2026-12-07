# Authentification et RBAC — Phase 2B.3

Tous les chemins ci-dessous sont préfixés par `/api/v1`. Le contrat `GET /health` n'a pas changé.

## Démarrage et premier administrateur

L'API ne crée ni rôles ni administrateur au démarrage. Pour initialiser de façon idempotente le catalogue RBAC et créer le premier compte, depuis `backend/` exécuter `python -m app.cli.bootstrap_admin`. Le CLI demande le nom et l'affichage puis deux saisies masquées. Le mot de passe doit avoir au moins 14 caractères, ne pas contenir le nom de compte, et utiliser trois catégories parmi minuscules, majuscules, chiffres et caractères spéciaux. L'opération est transactionnelle et refuse un second bootstrap dès qu'un compte portant le rôle admin existe. Aucun secret n'est passé en argument de commande.

Les bases sont créées et migrées séparément par l'administrateur. La Phase 2B.3 n'ajoute aucun changement de schéma. La base applicative doit exister avant le CLI. Voir `docs/provisionnement.md` pour la procédure complète de provisionnement.

## Flux CSRF et session

1. Appeler `GET /auth/csrf`, qui retourne `{"csrf_token":"…"}` et pose le cookie lisible `mikrotik_session_csrf`.
2. Pour `POST /auth/login`, renvoyer la valeur par `X-CSRF-Token`, avec le cookie. Le jeton pré-authentification est aléatoire, horodaté et signé HMAC; il expire après 15 minutes. Les mutations vérifient aussi `Origin` lorsqu'il est présent par rapport à `CORS_ORIGINS`.
3. Une connexion réussie crée un jeton de session opaque aléatoire; seule son empreinte SHA-256 est stockée. Le cookie de session est `HttpOnly`, `SameSite=Strict` par défaut, `Secure` selon la configuration et a la durée configurée. Le CSRF authentifié est dérivé de façon déterministe du jeton de session et d'une clé serveur; seule son empreinte est stockée. `GET /auth/csrf` le restaure pour les rechargements sans faire tourner les sessions ouvertes dans d'autres onglets.
4. Pour chaque mutation authentifiée, envoyer le cookie CSRF dans `X-CSRF-Token`. Le serveur vérifie le cookie, l'en-tête et l'empreinte enregistrée pour la session. Logout révoque en base puis supprime les deux cookies.

En production définir `APP_ENV=production`, `SESSION_COOKIE_SECURE=true` derrière HTTPS et `CSRF_SIGNING_KEY` avec au moins 32 caractères aléatoires. En développement HTTP, Secure est désactivé dans la configuration exemple pour que le navigateur local renvoie les cookies. Sans clé CSRF explicitement configurée, la clé de pré-authentification est propre au processus: utiliser un seul worker en développement; le déploiement multi-instance exige une clé partagée. `SameSite` n'est pas l'unique protection CSRF.

## Contrats

| Méthode et chemin | Accès | Corps / résultat |
|---|---|---|
| `GET /auth/csrf` | Public | Pose le cookie CSRF et renvoie `csrf_token`. |
| `POST /auth/login` | CSRF pré-authentification | `{ "username": "…", "password": "…" }`; 200 renvoie `user` avec rôles et permissions, ainsi que le jeton CSRF de session (jamais le jeton de session). Identifiants incorrects ou compte désactivé: réponse générique 401. Limite atteinte: 429. |
| `POST /auth/logout` | Session + CSRF | 204, révoque la session et efface les cookies. |
| `GET /auth/me` | Session | Identité, état, rôles et permissions effectives. |
| `GET /auth/sessions` | Session | Métadonnées des sessions du compte, sans jetons. |
| `DELETE /auth/sessions/{session_id}` | Session + CSRF | Le propriétaire peut révoquer sa session; `sessions.manage` autorise celle d'un autre compte. 204. |
| `GET /users` | `users.read` | Pagination `limit` (1–200), `offset`, recherche username/display_name. |
| `POST /users` | `users.manage` + CSRF | Username, display_name, password (12–128 caractères), role_ids optionnels. 201; conflit username 409. |
| `GET /users/{user_id}` | `users.read` | Profil sans hash ni secret. |
| `PATCH /users/{user_id}` | `users.manage` + CSRF | `display_name`, `is_active`, `password` ou `role_ids`. Un mot de passe changé invalide les sessions. |
| `DELETE /users/{user_id}` | `users.manage` + CSRF | Désactivation logique, révocation des sessions; 204. |
| `GET /roles` | `roles.read` | Catalogue des rôles système. |
| `GET /permissions` | `permissions.read` | Catalogue des permissions disponibles. |

Erreurs d'accès: 401 session absente/invalide, 403 permission/CSRF/origine refusée, 404 ressource absente, 409 conflit ou dernier administrateur, 422 validation, 429 limitation, 503 indisponibilité DB. Les détails de validation n'incluent pas la valeur soumise (en particulier le mot de passe).

Les champs de cookie et `X-CSRF-Token` sont documentés dans OpenAPI; le schéma de session est `SessionCookie`. Les clients navigateur doivent utiliser `credentials: "include"` et ne doivent jamais persister le jeton de session en localStorage/sessionStorage.

## Permissions et profils initiaux

Le seed `initialize_rbac(session)` ajoute sans doublon les permissions et rôles système, et complète les permissions assignées par défaut; il ne donne aucun rôle implicitement aux utilisateurs.

- `admin`: toutes les permissions du catalogue, y compris gestion des utilisateurs, sessions et rôles.
- `operator`: dashboard, lecture/gestion des routeurs, configuration, diagnostics, monitoring et création de sauvegarde.
- `reader`: lecture dashboard/routeurs/configuration/monitoring et téléchargement de sauvegarde.

Le catalogue contient `users.read`, `users.manage`, `roles.read`, `roles.manage`, `permissions.read`, `sessions.manage`, `dashboard.read`, `routers.read`, `routers.manage`, `router.config.read`, `router.config.write`, `diagnostics.run`, `monitoring.read`, `backup.create`, `backup.download`, `backup.restore`, `audit.read`, `settings.read`, `settings.manage`. La présence d'une permission ne signifie pas que le module métier correspondant existe. Les écritures de rôles ne sont pas exposées dans cette phase. Seul `roles.manage` peut attribuer le rôle admin; le dernier compte admin actif ne peut être désactivé ou rétrogradé.

## Limitation et journalisation

Valeurs configurables: `LOGIN_ATTEMPTS_PER_IDENTITY=5`, `LOGIN_ATTEMPTS_PER_IP=20`, `LOGIN_RATE_WINDOW_SECONDS=900`. Il s'agit d'une fenêtre glissante en mémoire, par adresse et identité puis par adresse seule; elle expire automatiquement et se réinitialise au redémarrage. Elle résiste au simple changement de nom, mais n'est pas partagée entre workers/instances et derrière un proxy non configuré plusieurs clients peuvent partager l'adresse observée. Pour plusieurs instances, remplacer ce mécanisme par un stockage partagé avant exposition publique.

Les événements `login_success`, `login_failure`, `logout`, `session_revoked`, `user_created`, `user_deactivated`, `user_roles_changed` et `password_changed` sont techniques et structurés. Ils n'incluent pas mot de passe, hash, jeton ou nom d'utilisateur. Ils ne remplacent pas le journal d'audit persistant qui reste à créer.

## Tests

Avec une base dédiée `TEST_DATABASE_URL` pointant sur `mikrotik_manager_test` et migrée à `0001_identity`, lancer `python -m pytest -q`. Les tests d'intégration contrôlent le nom réel de la base et la révision avant insertion; ils ne migrent pas et ne modifient pas la base applicative. Les lignes d'essai portent un préfixe unique et sont supprimées à la fin.
