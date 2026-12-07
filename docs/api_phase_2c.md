# API Phase 2C — Routeurs MikroTik

Tous les chemins ci-dessous sont préfixés par `/api/v1`. Les endpoints exigent un cookie de session valide. Les requêtes mutantes exigent aussi le cookie CSRF associé et l’en-tête `X-CSRF-Token`.

## Routeurs

| Méthode | Chemin | Permission | Résultat |
|---|---|---|---|
| GET | `/routers` | `routers.read` | Liste, filtre optionnel `search` |
| POST | `/routers` | `routers.manage` + CSRF | Création |
| GET | `/routers/{id}` | `routers.read` | Détail d’inventaire |
| PATCH | `/routers/{id}` | `routers.manage` + CSRF | Mise à jour partielle |
| DELETE | `/routers/{id}` | `routers.manage` + CSRF | Suppression de l’inventaire uniquement |
| POST | `/routers/{id}/test-connection` | `routers.manage` + CSRF | Test explicite de connexion |
| GET | `/routers/{id}/system-info` | `routers.read` | Informations système |

Les réponses d’inventaire n’incluent jamais le mot de passe chiffré. Le mot de passe en clair n’est renvoyé par aucune route. Une mise à jour qui omet le mot de passe conserve le secret. Le mode simulé doit être demandé explicitement via `is_mock: true`; il est annoté dans toutes les réponses métier et l’interface.

## Interfaces

| Méthode | Chemin | Permission |
|---|---|---|
| GET | `/routers/{id}/interfaces` | `router.config.read` |
| POST | `/routers/{id}/interfaces/{name}/enable` | `router.config.write` + CSRF |
| POST | `/routers/{id}/interfaces/{name}/disable` | `router.config.write` + CSRF |

Les écritures d’interface sont directes et ont un effet sur le routeur physique. L’interface demande une seconde action de confirmation avant l’appel.

## Transport et secrets

- Les secrets d’équipements sont chiffrés par Fernet avec `FERNET_KEY`. Une clé absente/interrompue ne déclenche aucun chiffrement de secours : l’opération échoue.
- Générer une clé pour un environnement neuf avec `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"`. La clé est une donnée opérationnelle critique : la sauvegarder hors de la base et la conserver lors des rotations.
- Le port 8728 RouterOS est sans chiffrement TLS. Préférer 8729 avec un certificat vérifiable. Le client TLS utilise le magasin de confiance système, sans désactivation de la vérification.
- Les appels librouteros synchrones sont isolés dans un thread, avec délai de cinq secondes. Les erreurs externes sont normalisées et ne contiennent pas les identifiants.
- Les mots de passe transmis à librouteros sont validés ASCII en raison de la contrainte du client. Les secrets restent stockés/traités en UTF-8 par Fernet.

## Persistance

La migration `0002_routers` suit `0001_identity`. Elle ajoute la table d’inventaire et les quatre permissions routeur; elle relie ces permissions aux rôles intégrés existants `admin`, `operator` et `reader`. Les rôles personnalisés restent inchangés. La migration n’est pas appliquée par cette phase.
