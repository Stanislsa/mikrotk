from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Permission, Role

PERMISSION_CATALOG: dict[str, str] = {
    "users.read": "Consulter les utilisateurs",
    "users.manage": "Créer et gérer les utilisateurs",
    "roles.read": "Consulter les rôles",
    "roles.manage": "Attribuer ou modifier les rôles système",
    "permissions.read": "Consulter le catalogue des permissions",
    "sessions.manage": "Révoquer les sessions d'autres utilisateurs",
    "dashboard.read": "Consulter le tableau de bord",
    "routers.read": "Consulter les routeurs",
    "routers.manage": "Gérer les routeurs",
    "router.config.read": "Consulter la configuration des routeurs",
    "router.config.write": "Modifier la configuration des routeurs",
    "diagnostics.run": "Exécuter les diagnostics",
    "monitoring.read": "Consulter le monitoring",
    "backup.create": "Créer une sauvegarde",
    "backup.download": "Télécharger une sauvegarde",
    "backup.restore": "Restaurer une sauvegarde",
    "audit.read": "Consulter les événements d'audit",
    "settings.read": "Consulter les paramètres",
    "settings.manage": "Gérer les paramètres",
}

ROLE_DEFAULTS: dict[str, tuple[str, ...]] = {
    "admin": tuple(PERMISSION_CATALOG),
    "operator": (
        "dashboard.read", "routers.read", "routers.manage", "router.config.read",
        "router.config.write", "diagnostics.run", "monitoring.read", "backup.create",
    ),
    "reader": (
        "dashboard.read", "routers.read", "router.config.read", "monitoring.read", "backup.download",
    ),
}


def initialize_rbac(session: Session) -> None:
    """Ajoute les permissions et rôles système manquants; n'accorde rien aux users."""
    permissions = {p.code: p for p in session.scalars(select(Permission)).all()}
    for code, description in PERMISSION_CATALOG.items():
        permissions.setdefault(code, Permission(code=code, description=description))
    session.add_all([permission for permission in permissions.values() if permission not in session])
    roles = {role.name: role for role in session.scalars(select(Role)).all()}
    for name in ROLE_DEFAULTS:
        roles.setdefault(name, Role(name=name, description=f"Rôle système {name}"))
    session.add_all([role for role in roles.values() if role not in session])
    session.flush()
    for name, codes in ROLE_DEFAULTS.items():
        role = roles[name]
        existing = {permission.code for permission in role.permissions}
        role.permissions.extend(permissions[code] for code in codes if code not in existing)
    session.flush()
