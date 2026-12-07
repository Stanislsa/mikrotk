# Stratégie d'Identification et de Confiance des NAS

**Date** : 7 décembre 2026  
**Phase** : PHASE 2D.3.1 — Fiabilisation de l'API RADIUS  
**Version** : 1.0

---

## 1. Architecture de Confiance

### 1.1 Chaîne d'Authentification

```
MikroTik (NAS) → FreeRADIUS → FastAPI → PostgreSQL
```

### 1.2 Responsabilités

| Composant | Responsabilité |
|-----------|----------------|
| **MikroTik** | Authentifie l'utilisateur final, transmet les requêtes RADIUS à FreeRADIUS |
| **FreeRADIUS** | Valide le NAS via sa configuration clients RADIUS, délègue l'authentification à FastAPI via REST |
| **FastAPI** | Authentifie FreeRADIUS (API key + IP whitelist), valide les données transmises par le serveur de confiance |
| **PostgreSQL** | Stocke les identités, affectations et accounting |

---

## 2. Identification du NAS

### 2.1 Au niveau FreeRADIUS

FreeRADIUS valide le NAS via sa configuration `clients.conf` :

```
client mikrotik_router_1 {
    ipaddr = 192.168.1.1
    secret = radius_shared_secret
    shortname = mikrotik1
}
```

**Validation** : FreeRADIUS vérifie l'adresse IP et le secret RADIUS du NAS.

### 2.2 Au niveau FastAPI

FastAPI identifie FreeRADIUS comme client HTTP, pas le MikroTik directement :

**IP TCP observée** : L'adresse IP de la connexion TCP est celle de FreeRADIUS (ou de son proxy), pas du MikroTik.

**Validation** :
- API key : `X-Internal-API-Key` pour authentifier FreeRADIUS
- IP whitelist : `ALLOWED_ROUTER_IPS` contient les IPs autorisées de FreeRADIUS

**Note** : FastAPI fait confiance à FreeRADIUS pour avoir validé le NAS. L'identifiant NAS dans le JSON (`nas_identifier`) est transmis par FreeRADIUS et considéré comme fiable car FreeRADIUS est un serveur de confiance.

---

## 3. Stratégie de Confiance

### 3.1 Frontière de Confiance

**Zone de confiance** : Le lien FreeRADIUS ↔ FastAPI est sécurisé par :
- API key partagée (`INTERNAL_API_KEY`)
- IP whitelist (`ALLOWED_ROUTER_IPS`)
- HTTPS avec TLS 1.2+
- Validation du certificat serveur côté FreeRADIUS

**Zone non fiable** : Le lien MikroTik ↔ FreeRADIUS utilise le protocole RADIUS standard avec secret partagé.

### 3.2 Flux de Données NAS

1. **MikroTik → FreeRADIUS** : RADIUS avec secret partagé
2. **FreeRADIUS** : Valide le NAS via `clients.conf`
3. **FreeRADIUS → FastAPI** : HTTPS avec API key
4. **FastAPI** : Valide FreeRADIUS via API key + IP whitelist
5. **FastAPI** : Utilise `nas_identifier` transmis par FreeRADIUS (fiable)

### 3.3 Identifiant NAS

**Champ** : `nas_identifier` (VARCHAR(128))

**Source** : Transmis par FreeRADIUS dans le JSON REST

**Valeurs possibles** :
- Adresse IP du NAS (ex: `192.168.1.1`)
- Identifiant configuré dans FreeRADIUS (ex: `mikrotik1`)

**Utilisation** :
- Clé d'idempotence avec `radius_session_id`
- Identification de la source de l'événement accounting
- Filtrage et reporting

---

## 4. Sécurité

### 4.1 API Key

**Stockage** : Variable d'environnement `INTERNAL_API_KEY`

**Comparaison** : `secrets.compare_digest()` pour éviter les attaques par timing

**Rotation** : Possible via modification de la variable d'environnement

### 4.2 IP Whitelist

**Variable** : `ALLOWED_ROUTER_IPS` (séparé par des virgules)

**Validation** : Comparaison avec `request.client.host` (IP TCP réelle)

**Note** : Cette IP est celle de FreeRADIUS, pas du MikroTik

### 4.3 TLS

**Exigence** : HTTPS obligatoire entre FreeRADIUS et FastAPI

**TLS 1.2+** minimum

**Validation du certificat** : Côté FreeRADIUS, validation du certificat serveur FastAPI

### 4.4 Limitation de Débit

**Variable** : `INTERNAL_RADIUS_RATE_LIMIT`

**Portée** : Par IP TCP (FreeRADIUS)

**Implémentation** : À ajouter avec un middleware FastAPI

---

## 5. Limitations

### 5.1 IP TCP vs IP NAS

**Problème** : L'IP TCP observée par FastAPI est celle de FreeRADIUS, pas du MikroTik.

**Solution** :
- FreeRADIUS valide le NAS via sa configuration RADIUS
- FastAPI fait confiance à FreeRADIUS pour l'identité NAS
- `nas_identifier` dans le JSON est considéré fiable car transmis par un serveur de confiance

### 5.2 Proxy

**Si FreeRADIUS est derrière un proxy** :
- L'IP TCP observée est celle du proxy
- La whitelist doit inclure l'IP du proxy
- TLS mutual (mTLS) est recommandé pour une identification plus forte

---

## 6. Recommandations

### 6.1 Pour la Phase 2D.3.1

- Documenter l'architecture de confiance
- Implémenter la limitation de débit
- Créer des tests de contrat API

### 6.2 Pour la Phase 2D.3.2 (Installation FreeRADIUS)

- Configurer `clients.conf` avec les NAS autorisés
- Configurer le module REST avec l'URL FastAPI
- Configurer TLS avec validation du certificat
- Tester la chaîne complète

### 6.3 Pour la Phase 2D.4 (Tests d'intégration)

- Tester avec FreeRADIUS réel
- Tester la validation NAS côté FreeRADIUS
- Tester la chaîne complète MikroTik → FreeRADIUS → FastAPI

---

**Rédigé par** : Cascade (Assistant IA)  
**Date** : 7 décembre 2026  
**Version** : 1.0
