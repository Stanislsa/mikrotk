# Rapport technique — Phase 2C

**Date :** 7 décembre 2026  
**Objet :** intégration initiale RouterOS, inventaire, lecture système et interfaces.

## 1. Résultat

Le socle Phase 2C est implémenté. Il comprend une API FastAPI protégée, une persistance dédiée, le chiffrement des secrets, un adaptateur librouteros et un adaptateur de simulation explicite, ainsi qu’une page frontend de gestion des routeurs et des interfaces.

La Phase 2C ne constitue pas encore l’implémentation des modules DHCP, DNS, VLAN, NAT, firewall, HotSpot, RADIUS, diagnostics, sauvegardes ou monitoring. Ces pages demeurent signalées comme indisponibles et aucun faux résultat métier n’y est présenté.

## 2. Modifications réalisées

### Backend

- Modèle d’inventaire `Router` dans `backend/app/models/router.py`; nom unique, hôte/port, utilisateur, mot de passe chiffré, état actif/simulé, dernière connexion et code d’erreur.
- Schémas d’entrée/sortie et validations dans `backend/app/schemas/router.py`; validation IP/DNS, port et mot de passe ASCII requis par librouteros. Les réponses excluent le secret.
- Clé Fernet en configuration et fonctions de chiffrement dans `backend/app/core/config.py` et `backend/app/security/secrets.py`. Aucun fallback vers une clé éphémère ou le clair. La configuration locale ignorée du contrôle de version a été préparée avec une clé Fernet; sa valeur n’est jamais affichée ni inscrite au rapport.
- Dépendances déclarées dans `backend/pyproject.toml` : `cryptography>=44,<52` et `librouteros>=3.4.3,<4`; versions installées dans l’environnement local vérifiées pendant l’implémentation : cryptography 51.0.1 et librouteros 3.4.3.
- Contrat adaptateur commun et implémentations `MockRouterAdapter` / `MikrotikAdapter` dans `backend/app/services/adapters/`. Les appels synchrones librouteros sont isolés avec `asyncio.to_thread`, les erreurs exposées sont génériques, le délai réseau est borné à cinq secondes, et le client est fermé.
- Le port 8729 utilise TLS avec vérification de certificat par défaut. Le port 8728 est en clair; l’interface affiche maintenant un avertissement lorsque ce port est choisi en mode physique.
- CRUD, tests de connexion explicites, informations système et opérations d’interface dans `backend/app/services/routers.py`; endpoints dans `backend/app/api/v1/endpoints/routers.py` et `interfaces.py`.
- Permissions de lecture/gestion et CSRF sur les mutations. La migration ajoute les permissions Phase 2C aux rôles intégrés existants; elle n’altère pas les rôles personnalisés.
- Migration isolée `0002_routers`, dépendante de `0001_identity`; elle crée la table et ses index, puis ajoute les grants RouterOS.
- Le modèle Pydantic commun autorise la sérialisation des objets ORM avec `from_attributes=True`, nécessaire aux schémas de retour des endpoints.

### Frontend

- Service `routersApi` / `interfacesApi` raccordé aux routes livrées dans `frontend/src/services/api.js`.
- Route protégée `/routers`, permission `routers.read`, lien visible selon permissions, page dans `frontend/src/pages/routers/index.js`.
- La page permet la recherche, l’ajout/la modification/la suppression de l’inventaire, le test de connexion explicite, la lecture des informations système et interfaces, et une confirmation secondaire avant activation/désactivation.
- Le mode simulation est signalé. Les valeurs inconnues de mémoire et d’uptime restent absentes, sans données présentées comme réelles.
- Les écouteurs de page et de modale sont annulés avec leur cycle de vie. Les erreurs d’API et l’état vide sont affichés.
- Mise à jour des styles professionnels et tests unitaires / E2E.

## 3. Contrats API exposés

Préfixe commun `/api/v1` :

| Méthode | Route | Permission |
|---|---|---|
| GET | `/routers?search=...` | `routers.read` |
| POST | `/routers` | `routers.manage` + CSRF |
| GET | `/routers/{router_id}` | `routers.read` |
| PATCH | `/routers/{router_id}` | `routers.manage` + CSRF |
| DELETE | `/routers/{router_id}` | `routers.manage` + CSRF |
| POST | `/routers/{router_id}/test-connection` | `routers.manage` + CSRF |
| GET | `/routers/{router_id}/system-info` | `routers.read` |
| GET | `/routers/{router_id}/interfaces` | `router.config.read` |
| POST | `/routers/{router_id}/interfaces/{name}/enable` | `router.config.write` + CSRF |
| POST | `/routers/{router_id}/interfaces/{name}/disable` | `router.config.write` + CSRF |

Les routes sont présentes dans OpenAPI; le schéma ne déclare que l’authentification par cookie de session. Les routes mutantes utilisent en plus le contrôle CSRF de la session.

## 4. Fichiers examinés et preuves par emplacement

### Principaux fichiers examinés

- Backend : `backend/pyproject.toml`, `backend/requirements.txt`, `backend/.env.example`, `backend/app/core/config.py`, `backend/app/core/database.py`, `backend/app/core/exceptions.py`, `backend/app/core/logging.py`, modèles et schémas sous `backend/app/models/` et `backend/app/schemas/`, sécurité sous `backend/app/security/`, services RBAC/auth/routeurs/adaptateurs, endpoints sous `backend/app/api/v1/endpoints/`, `backend/app/api/v1/router.py`, migrations `0001_identity` et `0002_add_routers`, configuration et tests sous `backend/tests/`.
- Frontend : `frontend/package.json`, `frontend/vite.config.js`, `frontend/playwright.config.js`, `frontend/src/services/api.js`, `frontend/src/services/auth.js`, `frontend/src/router.js`, `frontend/src/main.js`, composants modale/notification, page Routeurs, styles, tests unitaires et E2E.
- Documentation : `docs/architecture_phase_2c.md`, `docs/api_phase_2c.md`, ce rapport.

### Anomalies détectées et corrigées

1. **Échec de sérialisation ORM possible** — `backend/app/schemas/common.py:5` : les schémas n’activaient pas `from_attributes`; une réponse FastAPI construite depuis un objet ORM pouvait échouer. Corrigé et couvert par `backend/tests/unit/test_routers.py:162`.
2. **Test altérant les métadonnées ORM** — `backend/tests/unit/test_models.py:19` : le test utilisait `set.pop()` pour vérifier une clé étrangère, en retirant celle-ci du mapping global. Les tests lancés ensuite échouaient lors de la configuration du mapper. Corrigé par lecture non mutante à la ligne 19, et attente du nouveau modèle Router ajoutée.
3. **Grants non propagés aux rôles déjà installés** — catalogue Python seul insuffisant après Phase 2B. `backend/migrations/versions/0002_add_routers.py:20-60` ajoute permissions et associations pour les rôles intégrés; le SQL a été vérifié en génération hors ligne.
4. **Écouteurs attachés trop longtemps** — `frontend/src/pages/routers/index.js:32-33,145-183` : les écouteurs de contrôles de modale partageaient le signal de page. Chaque modale possède désormais son contrôleur et l’annule à sa fermeture.
5. **Port RouterOS non chiffré** — le port par défaut 8728 ne chiffre pas l’API. Avertissement utilisateur dans `frontend/src/pages/routers/index.js:125-135`; l’adaptateur `backend/app/services/adapters/mikrotik.py:76-89` utilise une validation TLS stricte pour 8729 et transmet le nom d’hôte au contrôle de certificat.
6. **Nom d’hôte TLS manquant dans le premier wrapper** — la première version donnait à librouteros `SSLContext.wrap_socket` sans `server_hostname`, ce qui empêchait le mode par défaut `check_hostname` de réussir. Corrigé dans `backend/app/services/adapters/mikrotik.py:78`, testé avec un contexte SSL stubé dans `backend/tests/unit/test_routers.py:73`; aucun handshake réseau n’a été lancé.

## 5. Commandes exécutées et résultats

Toutes les commandes backend de validation suivantes ont été exécutées depuis `backend/` :

| Commande | Résultat |
|---|---|
| `.venv\\Scripts\\python.exe -m pytest -q tests\\unit` | 23 passés; 1 avertissement Starlette concernant le client HTTP de test |
| `.venv\\Scripts\\python.exe -m compileall -q app migrations tests` | aucune erreur |
| `.venv\\Scripts\\python.exe -m alembic upgrade head --sql` | SQL produit pour `0001_identity` puis `0002_routers`, sans connexion à la base |
| Chargement OpenAPI et extraction des routes | 18 routes au total; 7 chemins routeurs/interfaces, authentification `SessionCookie` |

Toutes les commandes frontend ont été exécutées depuis `frontend/` :

| Commande | Résultat |
|---|---|
| `npm test` | 17 tests passés, 4 fichiers |
| `npm run lint` | ESLint sans erreur |
| `npm run build` | build Vite réussi; chunk Routeurs produit |
| `npm run test:e2e` | 5 tests Playwright passés, dont la page Routeurs en simulation |

Deux avertissements `ECONNREFUSED 127.0.0.1:8000` se sont produits au chargement initial des tests E2E non authentifiés, parce qu’aucun serveur backend n’était lancé. Ces cas testent la redirection de session; les scénarios d’API et de routeur utilisent des réponses interceptées par Playwright.

## 6. Compatibilité et sécurité

- Compatibilité de contrat vérifiée au niveau du client frontend, des routes FastAPI et de l’OpenAPI chargé localement.
- Le frontend utilise `credentials: include` et le mécanisme CSRF existant; les écritures backend vérifient le cookie et l’en-tête CSRF.
- Les permissions `routers.read`, `routers.manage`, `router.config.read` et `router.config.write` sont vérifiées côté serveur, et utilisées pour afficher/masquer les actions frontend.
- Le mot de passe est chiffré avant persistance. Il n’est pas inclus dans le schéma de sortie. Les exceptions de connexion ne sont ni envoyées avec leur texte brut ni journalisées avec les identifiants.
- Le simulateur retourne explicitement `is_mock=true`, une version `SIMULÉ` et `null` pour les métriques qu’il ne mesure pas.
- Les routes et permissions sont enregistrées, mais la compatibilité opérationnelle avec une base PostgreSQL existante reste non vérifiée jusqu’à exécution approuvée de la migration sur une base de test.

## 7. Points non vérifiables dans cette phase

- **PostgreSQL :** aucune base de développement, de test ou de production n’a été contactée; aucune migration n’a été appliquée. Les tests des services utilisent une base SQLite en mémoire; Alembic a été rendu en mode SQL hors ligne.
- **Routeur physique :** aucune connexion, lecture ni modification d’équipement n’a été effectuée. L’adaptateur réel a été testé par un faux client en mémoire seulement.
- **Réseau/TLS réel :** certificat, filtrage réseau, version RouterOS, permissions de l’utilisateur API et comportement du modèle matériel restent à vérifier avec un routeur de test autorisé.
- **Fonctionnalités ultérieures :** aucun contrat ou écran métier n’est fourni pour DHCP, IP, bridge/VLAN, DNS, routage, NAT, pare-feu, HotSpot, RADIUS, sauvegardes et diagnostics.
- **Déploiement :** le mode production, HTTPS, politique de rotation/récupération de `FERNET_KEY` et proxy de production n’ont pas été exécutés.

## 8. Architecture recommandée et ordre des prochaines phases

1. Faire relire le SQL hors ligne et la stratégie additive des grants; faire une sauvegarde, puis appliquer `0002_routers` à une **base de test isolée** après validation explicite. Contrôler les permissions des trois rôles intégrés et les migrations Alembic.
2. Préparer un environnement de test sécurisé : sauvegarde de la clé Fernet hors base, HTTPS, certificat RouterOS vérifiable, compte RouterOS à permissions minimales et règles réseau restrictives.
3. Après autorisation distincte de connexion, vérifier connexion, collecte système, liste d’interfaces et changements d’état sur un équipement de laboratoire; documenter le retour arrière des changements d’interface.
4. Stabiliser ce contrat Routeurs/Interfaces et ses contrôles avant d’ouvrir la phase suivante.
5. Concevoir les contrats backend module par module (adresses et interfaces, puis DHCP/DNS, routage/firewall, monitoring/diagnostics), avec permissions explicites, audit, tests de service et E2E par capacité.

**Recommandation :** la prochaine étape doit être la revue puis l’application contrôlée de `0002_routers` sur une base de test isolée. Ne pas commencer l’extension aux configurations RouterOS tant que cette validation et un test matériel de laboratoire autorisé ne sont pas terminés.
