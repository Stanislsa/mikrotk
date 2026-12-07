# Architecture Phase 2C - Intégration des modules MikroTik

**Date :** 7 décembre 2026  
**Objectif :** Définir l'architecture modulaire pour la communication avec RouterOS sans fragiliser le socle validé en Phase 2B.3

> **État du document :** la conception initiale ci-dessous est conservée comme historique. La réalisation effective et les décisions finales sont consignées dans [le rapport Phase 2C](rapport_phase_2c.md) et le [contrat API Phase 2C](api_phase_2c.md). Plusieurs extraits de la proposition ci-dessous sont illustratifs et ne décrivent pas le code livré (notamment les valeurs simulées, la taille de colonne, le traitement asynchrone et l’absence initialement envisagée de CSRF).

## État réalisé

- CRUD d’inventaire des routeurs, test de connexion explicite, lecture système et opérations d’activation/désactivation des interfaces.
- Adaptateur de simulation déterministe séparé de l’adaptateur librouteros physique. Les résultats simulés portent `is_mock` et n’inventent pas mémoire ou temps de fonctionnement.
- Secrets chiffrés avec Fernet et clé d’environnement obligatoire pour la création; aucun repli en clair ou avec clé éphémère.
- RBAC et CSRF pour les mutations; les permissions intégrées sont ajoutées par la migration.
- La migration `0002_routers` dépend de `0001_identity`; elle a uniquement été produite en SQL hors ligne dans cette phase.
- Le modèle stocke le texte d’erreur sous forme de code stable et utilise une colonne chiffrée de 512 caractères.
- L’API synchronique librouteros fonctionne dans un thread pour ne pas bloquer la boucle FastAPI; le délai de connexion est borné.
- La page frontend Routeurs est connectée aux routes correspondantes. Les autres modules métier restent indisponibles.
- Aucune base PostgreSQL n’a été contactée et aucun équipement physique n’a été sondé pendant la validation.

---

## 1. Audit préalable de l'existant

### 1.1 Backend

**État actuel :**
- Aucun code lié aux routeurs MikroTik
- Endpoints existants : `/health`, `/auth/*`, `/users/*`, `/roles`, `/permissions`
- Modèles existants : User, Role, Permission, UserSession, associations
- Aucun modèle Router, Interface, etc.
- Aucun service lié aux routeurs
- Aucune dépendance pour MikroTik dans `pyproject.toml`

**Structure API :**
```
backend/app/api/v1/endpoints/
├── auth.py          (authentification, sessions)
├── health.py        (health check)
├── rbac.py          (rôles, permissions)
└── users.py         (CRUD utilisateurs)
```

### 1.2 Frontend

**État actuel :**
- L'API client (`src/services/api.js`) contient déjà des stubs pour :
  - `routersApi` : list, get, create, update, delete, testConnection
  - `interfacesApi` : list, get, enable, disable
  - `networkApi` : getDhcpLeases, getArpTable, ping
  - `firewallApi` : getRules, createRule, updateRule, deleteRule
  - `monitoringApi` : getStats, getHistory
- Ces stubs appellent des endpoints backend qui n'existent pas encore
- Le dashboard affiche un état des services (modifié par l'utilisateur)

**Impact :** Les stubs frontend définissent déjà le contrat API. L'implémentation backend doit respecter ce contrat.

### 1.3 Tests

**État actuel :**
- Aucun test lié aux routeurs
- 47 tests existants (30 backend, 17 frontend)
- Tous passants

---

## 2. Architecture des modules RouterOS

### 2.1 Principes de conception

**1. Séparation des préoccupations**
- Couche API : Endpoints FastAPI avec authentification/autorisation
- Couche Service : Logique métier et orchestration
- Couche Adaptateur : Communication avec RouterOS (physique ou simulé)
- Couche Modèle : ORM pour persistance des routeurs

**2. Abstraction pour tests**
- Interface commune pour les adaptateurs (physique et simulé)
- Injection de dépendances pour basculer entre modes
- Tests unitaires avec adaptateur simulé
- Tests d'intégration optionnels avec adaptateur physique

**3. Sécurité**
- Identifiants chiffrés en base (mot de passe RouterOS)
- Permissions RBAC pour toutes les opérations
- Logs d'audit pour les actions sensibles
- Validation des entrées

**4. Non-régression du socle**
- Aucune modification des modèles existants (User, Role, Permission, UserSession)
- Aucune modification des endpoints existants
- Aucune modification de la base de production
- Nouveaux modèles dans une migration séparée

### 2.2 Structure proposée

```
backend/
├── app/
│   ├── api/
│   │   └── v1/
│   │       ├── endpoints/
│   │       │   ├── routers.py          (CRUD routeurs)
│   │       │   ├── interfaces.py       (Gestion interfaces)
│   │       │   ├── network.py          (DHCP, ARP, ping)
│   │       │   ├── firewall.py         (Règles firewall)
│   │       │   └── monitoring.py       (Statistiques)
│   │       └── router.py               (Inclusion des nouveaux routers)
│   ├── models/
│   │   ├── router.py                   (Modèle Router)
│   │   └── __init__.py                (Export Router)
│   ├── schemas/
│   │   ├── router.py                   (Schemas Router)
│   │   └── __init__.py                (Export schemas)
│   ├── services/
│   │   ├── routers.py                  (Service métier routeurs)
│   │   └── adapters/
│   │       ├── base.py                (Interface adaptateur)
│   │       ├── mikrotik.py            (Adaptateur physique librouteros)
│   │       └── mock.py                (Adaptateur simulé)
│   └── security/
│       └── secrets.py                 (Chiffrement identifiants)
├── migrations/
│   └── versions/
│       └── 0002_add_routers.py        (Nouvelle migration)
└── tests/
    ├── unit/
    │   ├── test_adapters.py            (Tests adaptateurs)
    │   └── test_secrets.py             (Tests chiffrement)
    └── integration/
        └── test_routers.py            (Tests endpoints routeurs)
```

### 2.3 Dépendances

**Nouvelles dépendances backend (`pyproject.toml`) :**
```toml
dependencies = [
  # ... existantes ...
  "librouteros>=3.2,<4",      # Communication RouterOS via API
  "cryptography>=41,<44",     # Chiffrement identifiants
]
```

**Justification :**
- `librouteros` : Bibliothèque Python standard pour RouterOS API
- `cryptography` : Chiffrement Fernet pour les identifiants

---

## 3. Modèles de données

### 3.1 Modèle Router

**Table : `routers`**

```python
class Router(Base):
    __tablename__ = "routers"

    id: UUID = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    name: str = Column(String(128), nullable=False, unique=True)
    host: str = Column(String(255), nullable=False)
    port: int = Column(Integer, nullable=False, default=8728)
    username: str = Column(String(64), nullable=False)
    password_encrypted: str = Column(String(255), nullable=False)  # Fernet encrypted
    is_active: bool = Column(Boolean, nullable=False, default=True)
    is_mock: bool = Column(Boolean, nullable=False, default=False)  # True = simulé
    last_connected_at: datetime | None = Column(DateTime(timezone=True))
    last_error: str | None = Column(Text)
    created_at: datetime = Column(DateTime(timezone=True), server_default=func.now())
    updated_at: datetime = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Relations
    # interfaces: List[Interface] = relationship("Interface", back_populates="router")
```

**Champs :**
- `id` : UUID (clé primaire)
- `name` : Nom unique du routeur (ex: "Routeur Principal")
- `host` : Adresse IP ou hostname
- `port` : Port API RouterOS (défaut 8728)
- `username` : Nom d'utilisateur RouterOS
- `password_encrypted` : Mot de passe chiffré (Fernet)
- `is_active` : Routeur actif ou désactivé
- `is_mock` : True pour adaptateur simulé, False pour physique
- `last_connected_at` : Dernière connexion réussie
- `last_error` : Dernière erreur de connexion
- `created_at`, `updated_at` : Timestamps

### 3.2 Modèle Interface (Phase ultérieure)

**Table : `router_interfaces`** (implémentée dans une phase ultérieure)

```python
class RouterInterface(Base):
    __tablename__ = "router_interfaces"

    id: UUID = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    router_id: UUID = Column(UUID(as_uuid=True), ForeignKey("routers.id", ondelete="CASCADE"))
    name: str = Column(String(64), nullable=False)
    type: str = Column(String(32), nullable=False)  # ether, bridge, vlan, etc.
    is_running: bool = Column(Boolean, nullable=False)
    is_enabled: bool = Column(Boolean, nullable=False)
    mtu: int | None = Column(Integer)
    mac_address: str | None = Column(String(17))
    # ... autres champs RouterOS
```

---

## 4. Adaptateurs RouterOS

### 4.1 Interface de base

**Fichier :** `app/services/adapters/base.py`

```python
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any

@dataclass
class RouterSystemInfo:
    """Informations système RouterOS."""
    board_name: str
    version: str
    cpu: str
    memory: int
    uptime_seconds: int

@dataclass
class InterfaceInfo:
    """Informations interface."""
    name: str
    type: str
    is_running: bool
    is_enabled: bool
    mtu: int | None
    mac_address: str | None

class RouterAdapter(ABC):
    """Interface commune pour les adaptateurs RouterOS."""

    @abstractmethod
    async def test_connection(self) -> bool:
        """Teste la connexion au routeur."""
        pass

    @abstractmethod
    async def get_system_info(self) -> RouterSystemInfo:
        """Récupère les informations système."""
        pass

    @abstractmethod
    async def get_interfaces(self) -> list[InterfaceInfo]:
        """Récupère la liste des interfaces."""
        pass

    @abstractmethod
    async def enable_interface(self, name: str) -> bool:
        """Active une interface."""
        pass

    @abstractmethod
    async def disable_interface(self, name: str) -> bool:
        """Désactive une interface."""
        pass
```

### 4.2 Adaptateur physique (librouteros)

**Fichier :** `app/services/adapters/mikrotik.py`

```python
import librouteros
from librouteros import connect
from app.services.adapters.base import RouterAdapter, RouterSystemInfo, InterfaceInfo

class MikrotikAdapter(RouterAdapter):
    """Adaptateur physique utilisant librouteros."""

    def __init__(self, host: str, port: int, username: str, password: str):
        self.host = host
        self.port = port
        self.username = username
        self.password = password
        self._api = None

    async def _connect(self):
        """Établit la connexion API."""
        if self._api is None:
            self._api = connect(
                host=self.host,
                port=self.port,
                username=self.username,
                password=self.password
            )

    async def test_connection(self) -> bool:
        try:
            await self._connect()
            # Test simple : requête /system/resource
            list(self._api.path('/system/resource'))
            return True
        except Exception:
            return False

    async def get_system_info(self) -> RouterSystemInfo:
        await self._connect()
        resource = list(self._api.path('/system/resource'))[0]
        return RouterSystemInfo(
            board_name=resource.get('board-name', ''),
            version=resource.get('version', ''),
            cpu=resource.get('cpu', ''),
            memory=int(resource.get('free-memory', 0)) + int(resource.get('total-memory', 0)),
            uptime_seconds=int(resource.get('uptime', 0))
        )

    async def get_interfaces(self) -> list[InterfaceInfo]:
        await self._connect()
        interfaces = []
        for iface in self._api.path('/interface'):
            interfaces.append(InterfaceInfo(
                name=iface.get('name', ''),
                type=iface.get('type', ''),
                is_running=iface.get('running', False),
                is_enabled=iface.get('disabled', False) == False,
                mtu=iface.get('mtu'),
                mac_address=iface.get('mac-address')
            ))
        return interfaces

    async def enable_interface(self, name: str) -> bool:
        await self._connect()
        try:
            self._api.path('/interface').set(name, disabled=False)
            return True
        except Exception:
            return False

    async def disable_interface(self, name: str) -> bool:
        await self._connect()
        try:
            self._api.path('/interface').set(name, disabled=True)
            return True
        except Exception:
            return False
```

### 4.3 Adaptateur simulé (Mock)

**Fichier :** `app/services/adapters/mock.py`

```python
from app.services.adapters.base import RouterAdapter, RouterSystemInfo, InterfaceInfo

class MockRouterAdapter(RouterAdapter):
    """Adaptateur simulé pour les tests."""

    async def test_connection(self) -> bool:
        return True

    async def get_system_info(self) -> RouterSystemInfo:
        return RouterSystemInfo(
            board_name="RB4011iGS+",
            version="7.10",
            cpu="IPQ4019",
            memory=1073741824,
            uptime_seconds=86400
        )

    async def get_interfaces(self) -> list[InterfaceInfo]:
        return [
            InterfaceInfo(
                name="ether1",
                type="ether",
                is_running=True,
                is_enabled=True,
                mtu=1500,
                mac_address="B8:69:F4:12:34:56"
            ),
            InterfaceInfo(
                name="ether2",
                type="ether",
                is_running=False,
                is_enabled=False,
                mtu=1500,
                mac_address="B8:69:F4:12:34:57"
            ),
            InterfaceInfo(
                name="bridge-local",
                type="bridge",
                is_running=True,
                is_enabled=True,
                mtu=1500,
                mac_address="B8:69:F4:12:34:58"
            )
        ]

    async def enable_interface(self, name: str) -> bool:
        return name in ["ether1", "ether2", "bridge-local"]

    async def disable_interface(self, name: str) -> bool:
        return name in ["ether1", "ether2", "bridge-local"]
```

---

## 5. Service métier

**Fichier :** `app/services/routers.py`

```python
from uuid import UUID
from sqlalchemy.orm import Session
from app.models.router import Router
from app.services.adapters.base import RouterAdapter
from app.services.adapters.mikrotik import MikrotikAdapter
from app.services.adapters.mock import MockRouterAdapter
from app.security.secrets import decrypt_password

def get_adapter(router: Router) -> RouterAdapter:
    """Crée l'adaptateur approprié pour un routeur."""
    password = decrypt_password(router.password_encrypted)
    if router.is_mock:
        return MockRouterAdapter()
    return MikrotikAdapter(router.host, router.port, router.username, password)

class RouterService:
    """Service métier pour la gestion des routeurs."""

    def __init__(self, db: Session):
        self.db = db

    async def test_connection(self, router_id: UUID) -> dict:
        """Teste la connexion à un routeur."""
        router = self.db.get(Router, router_id)
        if not router:
            raise ValueError("Routeur non trouvé")
        
        adapter = get_adapter(router)
        success = await adapter.test_connection()
        
        # Mise à jour du routeur
        if success:
            router.last_connected_at = datetime.now(timezone.utc)
            router.last_error = None
        else:
            router.last_error = "Échec de connexion"
        
        self.db.commit()
        return {"success": success, "router_id": str(router_id)}

    async def get_system_info(self, router_id: UUID) -> dict:
        """Récupère les informations système."""
        router = self.db.get(Router, router_id)
        if not router:
            raise ValueError("Routeur non trouvé")
        
        adapter = get_adapter(router)
        info = await adapter.get_system_info()
        return {
            "router_id": str(router_id),
            "board_name": info.board_name,
            "version": info.version,
            "cpu": info.cpu,
            "memory": info.memory,
            "uptime_seconds": info.uptime_seconds
        }

    async def get_interfaces(self, router_id: UUID) -> list[dict]:
        """Récupère les interfaces du routeur."""
        router = self.db.get(Router, router_id)
        if not router:
            raise ValueError("Routeur non trouvé")
        
        adapter = get_adapter(router)
        interfaces = await adapter.get_interfaces()
        return [
            {
                "name": iface.name,
                "type": iface.type,
                "is_running": iface.is_running,
                "is_enabled": iface.is_enabled,
                "mtu": iface.mtu,
                "mac_address": iface.mac_address
            }
            for iface in interfaces
        ]
```

---

## 6. Sécurité des identifiants

### 6.1 Chiffrement Fernet

**Fichier :** `app/security/secrets.py`

```python
from cryptography.fernet import Fernet
from app.core.config import settings

# Clé de chiffrement (à définir dans config.py)
# FERNET_KEY doit être une clé base64 de 32 octets
_fernet = Fernet(settings.fernet_key)

def encrypt_password(password: str) -> str:
    """Chiffre un mot de passe."""
    return _fernet.encrypt(password.encode()).decode()

def decrypt_password(encrypted: str) -> str:
    """Déchiffre un mot de passe."""
    return _fernet.decrypt(encrypted.encode()).decode()
```

### 6.2 Configuration

**Ajout dans `app/core/config.py` :**

```python
class Settings(BaseSettings):
    # ... existantes ...
    
    fernet_key: str = Field(
        default="",
        description="Clé Fernet pour le chiffrement des identifiants (32 octets base64)"
    )
    
    @model_validator(mode="after")
    def validate_fernet_key(self) -> "Settings":
        if self.app_env == "production" and not self.fernet_key:
            raise ValueError("FERNET_KEY est requis en production.")
        if not self.fernet_key:
            # Clé par défaut pour développement (NE PAS UTILISER EN PRODUCTION)
            self.fernet_key = Fernet.generate_key().decode()
        return self
```

### 6.3 Variables d'environnement

**Ajout dans `.env.example` :**

```bash
FERNET_KEY=votre-clé-fernet-32-octets-en-base64
```

---

## 7. Endpoints API

### 7.1 Endpoints Routeurs

**Fichier :** `app/api/v1/endpoints/routers.py`

```python
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.schemas.router import RouterCreate, RouterRead, RouterUpdate
from app.security.dependencies import require_permission
from app.services.routers import RouterService

router = APIRouter(tags=["Routeurs"])

@router.get("/routers", response_model=list[RouterRead])
def list_routers(
    _: object = Depends(require_permission("routers.read")),
    db: Session = Depends(get_db)
):
    """Liste tous les routeurs."""
    # Implémentation avec pagination
    pass

@router.post("/routers", response_model=RouterRead, status_code=201)
def create_router(
    data: RouterCreate,
    _: object = Depends(require_permission("routers.manage")),
    db: Session = Depends(get_db)
):
    """Crée un nouveau routeur."""
    pass

@router.get("/routers/{id}", response_model=RouterRead)
def get_router(
    id: str,
    _: object = Depends(require_permission("routers.read")),
    db: Session = Depends(get_db)
):
    """Récupère un routeur."""
    pass

@router.patch("/routers/{id}", response_model=RouterRead)
def update_router(
    id: str,
    data: RouterUpdate,
    _: object = Depends(require_permission("routers.manage")),
    db: Session = Depends(get_db)
):
    """Met à jour un routeur."""
    pass

@router.delete("/routers/{id}", status_code=204)
def delete_router(
    id: str,
    _: object = Depends(require_permission("routers.manage")),
    db: Session = Depends(get_db)
):
    """Supprime un routeur."""
    pass

@router.post("/routers/{id}/test-connection")
async def test_connection(
    id: str,
    _: object = Depends(require_permission("routers.manage")),
    db: Session = Depends(get_db)
):
    """Teste la connexion à un routeur."""
    service = RouterService(db)
    return await service.test_connection(UUID(id))
```

### 7.2 Endpoints Interfaces

**Fichier :** `app/api/v1/endpoints/interfaces.py`

```python
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.security.dependencies import require_permission
from app.services.routers import RouterService

router = APIRouter(tags=["Interfaces"])

@router.get("/routers/{router_id}/interfaces")
async def list_interfaces(
    router_id: str,
    _: object = Depends(require_permission("routers.read")),
    db: Session = Depends(get_db)
):
    """Liste les interfaces d'un routeur."""
    service = RouterService(db)
    return await service.get_interfaces(UUID(router_id))

@router.post("/routers/{router_id}/interfaces/{name}/enable")
async def enable_interface(
    router_id: str,
    name: str,
    _: object = Depends(require_permission("router.config.write")),
    db: Session = Depends(get_db)
):
    """Active une interface."""
    pass

@router.post("/routers/{router_id}/interfaces/{name}/disable")
async def disable_interface(
    router_id: str,
    name: str,
    _: object = Depends(require_permission("router.config.write")),
    db: Session = Depends(get_db)
):
    """Désactive une interface."""
    pass
```

---

## 8. Migration Alembic

**Fichier :** `migrations/versions/0002_add_routers.py`

```python
"""add routers

Revision ID: 0002_routers
Revises: 0001_identity
Create Date: 2026-12-07

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = '0002_routers'
down_revision = '0001_identity'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'routers',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('name', sa.String(128), nullable=False),
        sa.Column('host', sa.String(255), nullable=False),
        sa.Column('port', sa.Integer(), nullable=False, server_default='8728'),
        sa.Column('username', sa.String(64), nullable=False),
        sa.Column('password_encrypted', sa.String(255), nullable=False),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('is_mock', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('last_connected_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('last_error', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('NOW()')),
        sa.UniqueConstraint('name'),
    )
    op.create_index('ix_routers_is_active', 'routers', ['is_active'])


def downgrade():
    op.drop_index('ix_routers_is_active', table_name='routers')
    op.drop_table('routers')
```

---

## 9. Tests

### 9.1 Tests unitaires adaptateurs

**Fichier :** `tests/unit/test_adapters.py`

```python
import pytest
from app.services.adapters.mock import MockRouterAdapter
from app.services.adapters.base import RouterSystemInfo

@pytest.mark.asyncio
async def test_mock_adapter_test_connection():
    adapter = MockRouterAdapter()
    assert await adapter.test_connection() is True

@pytest.mark.asyncio
async def test_mock_adapter_get_system_info():
    adapter = MockRouterAdapter()
    info = await adapter.get_system_info()
    assert isinstance(info, RouterSystemInfo)
    assert info.board_name == "RB4011iGS+"
    assert info.version == "7.10"

@pytest.mark.asyncio
async def test_mock_adapter_get_interfaces():
    adapter = MockRouterAdapter()
    interfaces = await adapter.get_interfaces()
    assert len(interfaces) == 3
    assert interfaces[0].name == "ether1"
```

### 9.2 Tests unitaires chiffrement

**Fichier :** `tests/unit/test_secrets.py`

```python
from app.security.secrets import encrypt_password, decrypt_password

def test_encrypt_decrypt():
    password = "test-password-123"
    encrypted = encrypt_password(password)
    decrypted = decrypt_password(encrypted)
    assert decrypted == password
    assert encrypted != password
```

### 9.3 Tests d'intégration routeurs

**Fichier :** `tests/integration/test_routers.py`

```python
import pytest
from uuid import uuid4
from app.models.router import Router
from app.services.routers import RouterService

@pytest.mark.asyncio
async def test_create_mock_router(db_session):
    router = Router(
        id=uuid4(),
        name="Test Router",
        host="192.168.1.1",
        port=8728,
        username="admin",
        password_encrypted="encrypted",
        is_mock=True
    )
    db_session.add(router)
    db_session.commit()
    
    service = RouterService(db_session)
    result = await service.test_connection(router.id)
    assert result["success"] is True
```

---

## 10. Implémentation progressive

### Étape 1 : Infrastructure (Jour 1)
- Ajouter dépendances dans `pyproject.toml`
- Créer `app/security/secrets.py`
- Mettre à jour `app/core/config.py` avec `fernet_key`
- Créer la migration `0002_add_routers.py`
- Tests unitaires chiffrement

### Étape 2 : Adaptateurs (Jour 2)
- Créer `app/services/adapters/base.py`
- Créer `app/services/adapters/mock.py`
- Créer `app/services/adapters/mikrotik.py`
- Tests unitaires adaptateurs

### Étape 3 : Modèles et schemas (Jour 3)
- Créer `app/models/router.py`
- Créer `app/schemas/router.py`
- Mettre à jour `app/models/__init__.py`
- Tests unitaires modèles

### Étape 4 : Service métier (Jour 4)
- Créer `app/services/routers.py`
- Tests unitaires service

### Étape 5 : Endpoints API (Jour 5)
- Créer `app/api/v1/endpoints/routers.py`
- Créer `app/api/v1/endpoints/interfaces.py`
- Mettre à jour `app/api/v1/router.py`
- Tests d'intégration endpoints

### Étape 6 : Frontend (Jour 6)
- Créer page de gestion des routeurs
- Connecter les stubs API existants
- Tests E2E

### Étape 7 : Validation (Jour 7)
- Exécuter tous les tests (backend + frontend)
- Vérifier non-régression (47 tests existants)
- Documentation mise à jour

---

## 11. Contraintes et règles

### 11.1 Interdictions

- ❌ Aucune modification de la base de production `mikrotik_manager`
- ❌ Aucune modification des modèles existants (User, Role, Permission, UserSession)
- ❌ Aucune modification des endpoints existants (auth, users, rbac, health)
- ❌ Aucune modification des tests existants
- ❌ Aucune connexion physique à des routeurs MikroTik sans validation

### 11.2 Obligations

- ✅ Utiliser l'adaptateur simulé pour les tests par défaut
- ✅ Chiffrer les identifiants en base
- ✅ Appliquer les permissions RBAC existantes
- ✅ Logger les événements de sécurité
- ✅ Maintenir les 47 tests existants passants
- ✅ Séparer la migration `0002_add_routers` de `0001_identity`

### 11.3 Sécurité

- ✅ Clé Fernet configurée en production
- ✅ Identifiants jamais en clair dans les logs
- ✅ Validation des entrées (host, port, username)
- ✅ Permissions `routers.read` et `routers.manage` appliquées
- ✅ Audit logging pour les opérations sensibles

---

## 12. Risques et mitigations

| Risque | Impact | Mitigation |
|--------|--------|------------|
| Dépendance librouteros incompatible | Bloquant | Version pincée dans pyproject.toml |
| Clé Fernet perdue | Perte identifiants | Documenter procédure sauvegarde |
| Adaptateur physique échoue | Tests bloqués | Toujours utiliser mock par défaut |
| Migration échoue en prod | Bloquant | Tester sur base de test d'abord |
| Fuite identifiants dans logs | Sécurité | Ne jamais logger password_encrypted |

---

## 13. Livrables

1. **Code backend** : Adaptateurs, modèles, schemas, services, endpoints
2. **Migration** : `0002_add_routers.py`
3. **Tests** : Unitaires et intégration
4. **Documentation** : Architecture et API
5. **Configuration** : Variables d'environnement

---

## 14. Critères de succès

- ✅ Tous les nouveaux tests passent
- ✅ Les 47 tests existants passent toujours
- ✅ L'adaptateur simulé fonctionne sans routeur physique
- ✅ Les identifiants sont chiffrés en base
- ✅ Les permissions RBAC sont appliquées
- ✅ La base de production n'est pas modifiée
- ✅ Le frontend peut se connecter aux nouveaux endpoints

---

**Signé :** Cascade AI Assistant  
**Date :** 7 décembre 2026
