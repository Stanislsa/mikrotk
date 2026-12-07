from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models import Permission, Role
from app.schemas.user import PermissionRead, RoleRead
from app.security.dependencies import require_permission

router = APIRouter(tags=["Autorisations"])


@router.get("/roles", response_model=list[RoleRead], summary="Lister les rôles")
def list_roles(
    _: object = Depends(require_permission("roles.read")), db: Session = Depends(get_db)
) -> list[RoleRead]:
    roles = db.scalars(select(Role).order_by(Role.name)).all()
    return [RoleRead(id=r.id, name=r.name, description=r.description) for r in roles]


@router.get("/permissions", response_model=list[PermissionRead], summary="Lister les permissions")
def list_permissions(
    _: object = Depends(require_permission("permissions.read")), db: Session = Depends(get_db)
) -> list[PermissionRead]:
    permissions = db.scalars(select(Permission).order_by(Permission.code)).all()
    return [PermissionRead(id=p.id, code=p.code, description=p.description) for p in permissions]
