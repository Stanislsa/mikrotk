from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models import Role
from app.schemas.common import Pagination
from app.schemas.user import UserCreateRequest, UserPatchRequest, UserRead
from app.security.sessions import clear_session_cookie
from app.security.dependencies import (
    AuthenticatedPrincipal,
    require_authenticated_csrf,
    require_permission,
)
from app.services.users import create_user, deactivate_user, get_user, list_users, update_user

router = APIRouter(prefix="/users", tags=["Utilisateurs"])


@router.get("", response_model=Pagination, summary="Lister les utilisateurs")
def users_list(
    limit: int = Query(50, ge=1, le=200), offset: int = Query(0, ge=0),
    search: str | None = Query(None, max_length=100),
    _: AuthenticatedPrincipal = Depends(require_permission("users.read")),
    db: Session = Depends(get_db),
) -> dict:
    return list_users(db, limit=limit, offset=offset, search=search)


@router.post("", response_model=UserRead, status_code=201, summary="Créer un utilisateur")
def users_create(
    payload: UserCreateRequest,
    _: None = Depends(require_authenticated_csrf),
    principal: AuthenticatedPrincipal = Depends(require_permission("users.manage")),
    db: Session = Depends(get_db),
) -> UserRead:
    if payload.role_ids:
        requested_roles = db.scalars(select(Role).where(Role.id.in_(payload.role_ids))).all()
        if any(role.name == "admin" for role in requested_roles) and "roles.manage" not in principal.permissions:
            raise HTTPException(status_code=403, detail="Permission insuffisante pour attribuer le rôle administrateur.")
    return create_user(db, payload)


@router.get("/{user_id}", response_model=UserRead, summary="Lire un utilisateur")
def users_get(
    user_id: UUID,
    _: AuthenticatedPrincipal = Depends(require_permission("users.read")),
    db: Session = Depends(get_db),
) -> UserRead:
    return get_user(db, user_id)


@router.patch("/{user_id}", response_model=UserRead, summary="Modifier un utilisateur")
def users_patch(
    user_id: UUID,
    payload: UserPatchRequest,
    response: Response,
    _: None = Depends(require_authenticated_csrf),
    principal: AuthenticatedPrincipal = Depends(require_permission("users.manage")),
    db: Session = Depends(get_db),
) -> UserRead:
    if payload.role_ids is not None:
        requested_roles = db.scalars(select(Role).where(Role.id.in_(payload.role_ids))).all()
        if any(role.name == "admin" for role in requested_roles) and "roles.manage" not in principal.permissions:
            raise HTTPException(status_code=403, detail="Permission insuffisante pour attribuer le rôle administrateur.")
    result = update_user(db, user_id, payload, principal.user.id)
    if user_id == principal.user.id and (payload.is_active is False or payload.password is not None):
        clear_session_cookie(response)
    return result


@router.delete("/{user_id}", status_code=204, summary="Désactiver un utilisateur")
def users_delete(
    user_id: UUID,
    response: Response,
    _: None = Depends(require_authenticated_csrf),
    principal: AuthenticatedPrincipal = Depends(require_permission("users.manage")),
    db: Session = Depends(get_db),
) -> Response:
    deactivate_user(db, user_id)
    if user_id == principal.user.id:
        clear_session_cookie(response)
    response.status_code = 204
    response.body = b""
    return response
