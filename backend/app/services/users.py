from __future__ import annotations

from uuid import UUID

from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import ApiError
from app.core.logging import security_event
from app.models import Role, User, UserSession
from app.schemas.user import UserCreateRequest, UserPatchRequest, UserRead
from app.security.passwords import hash_password

def _user_read(user: User) -> UserRead:
    return UserRead(
        id=user.id, username=user.username, display_name=user.display_name, is_active=user.is_active,
        created_at=user.created_at, updated_at=user.updated_at, last_login_at=user.last_login_at,
        role_names=sorted(role.name for role in user.roles),
    )


def _roles_by_id(db: Session, role_ids: list[UUID]) -> list[Role]:
    roles = db.scalars(select(Role).where(Role.id.in_(set(role_ids)))).all() if role_ids else []
    if len(roles) != len(set(role_ids)):
        raise ApiError(422, "unknown_role", "Un ou plusieurs rôles sont inconnus.")
    return list(roles)


def list_users(db: Session, *, limit: int, offset: int, search: str | None) -> dict:
    query = select(User).options(selectinload(User.roles)).order_by(User.username)
    count_query = select(func.count(User.id))
    if search:
        pattern = f"%{search.strip()}%"
        criterion = or_(User.username.ilike(pattern), User.display_name.ilike(pattern))
        query = query.where(criterion)
        count_query = count_query.where(criterion)
    total = db.scalar(count_query) or 0
    users = db.scalars(query.limit(limit).offset(offset)).all()
    return {"items": [_user_read(user).model_dump(mode="json") for user in users],
            "total": total, "limit": limit, "offset": offset}


def get_user(db: Session, user_id: UUID) -> UserRead:
    user = db.scalar(select(User).where(User.id == user_id).options(selectinload(User.roles)))
    if user is None:
        raise ApiError(404, "user_not_found", "Utilisateur introuvable.")
    return _user_read(user)


def create_user(db: Session, payload: UserCreateRequest) -> UserRead:
    roles = _roles_by_id(db, payload.role_ids)
    user = User(username=payload.username.casefold(), display_name=payload.display_name,
                password_hash=hash_password(payload.password), roles=roles)
    db.add(user)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ApiError(409, "username_conflict", "Impossible de créer un utilisateur avec ces informations.") from exc
    db.refresh(user)
    security_event("user_created", str(user.id))
    return get_user(db, user.id)


def _active_admin_count(db: Session) -> int:
    # Lock the stable role row so concurrent requests cannot disable the final admins.
    admin_role = db.scalar(select(Role).where(Role.name == "admin").with_for_update())
    if admin_role is None:
        return 0
    return db.scalar(
        select(func.count(func.distinct(User.id)))
        .join(User.roles)
        .where(User.is_active.is_(True), Role.id == admin_role.id)
    ) or 0


def update_user(db: Session, user_id: UUID, payload: UserPatchRequest, actor_id: UUID) -> UserRead:
    user = db.scalar(select(User).where(User.id == user_id).options(selectinload(User.roles)))
    if user is None:
        raise ApiError(404, "user_not_found", "Utilisateur introuvable.")
    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        raise ApiError(422, "empty_update", "Aucune modification fournie.")
    if any(value is None for key, value in changes.items() if key in {"display_name", "is_active", "password", "role_ids"}):
        raise ApiError(422, "invalid_null", "Les champs fournis ne peuvent pas être nuls.")
    new_roles = _roles_by_id(db, changes.pop("role_ids")) if "role_ids" in changes else None
    if new_roles is not None and user.id == actor_id and any(role.name == "admin" for role in new_roles) and "admin" not in {r.name for r in user.roles}:
        raise ApiError(403, "self_admin_assignment_forbidden", "Vous ne pouvez pas vous attribuer le rôle administrateur.")
    is_active_admin = user.is_active and any(role.name == "admin" for role in user.roles)
    removes_admin = new_roles is not None and not any(role.name == "admin" for role in new_roles)
    disables_admin = changes.get("is_active") is False
    if is_active_admin and (removes_admin or disables_admin) and _active_admin_count(db) <= 1:
        raise ApiError(409, "last_admin_protected", "Le dernier administrateur actif ne peut pas être désactivé ou rétrogradé.")

    if "display_name" in changes:
        user.display_name = changes["display_name"]
    revoked_sessions = 0
    if "is_active" in changes:
        user.is_active = changes["is_active"]
        if not user.is_active:
            revoked_sessions += db.query(UserSession).filter(UserSession.user_id == user.id, UserSession.revoked_at.is_(None)).update(
                {UserSession.revoked_at: func.now()}, synchronize_session=False
            )
    if "password" in changes:
        user.password_hash = hash_password(changes["password"])
        revoked_sessions += db.query(UserSession).filter(UserSession.user_id == user.id, UserSession.revoked_at.is_(None)).update(
            {UserSession.revoked_at: func.now()}, synchronize_session=False
        )
    if new_roles is not None:
        user.roles = new_roles
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ApiError(409, "user_conflict", "La modification ne peut pas être enregistrée.") from exc
    if changes.get("is_active") is False:
        security_event("user_deactivated", str(user.id))
    if revoked_sessions:
        security_event("session_revoked", str(user.id))
    if "password" in changes:
        security_event("password_changed", str(user.id))
    if new_roles is not None:
        security_event("user_roles_changed", str(user.id))
    return get_user(db, user.id)


def deactivate_user(db: Session, user_id: UUID) -> None:
    user = db.scalar(select(User).where(User.id == user_id).options(selectinload(User.roles)))
    if user is None:
        raise ApiError(404, "user_not_found", "Utilisateur introuvable.")
    if user.is_active and any(role.name == "admin" for role in user.roles) and _active_admin_count(db) <= 1:
        raise ApiError(409, "last_admin_protected", "Le dernier administrateur actif ne peut pas être désactivé.")
    user.is_active = False
    revoked_sessions = db.query(UserSession).filter(UserSession.user_id == user.id, UserSession.revoked_at.is_(None)).update(
        {UserSession.revoked_at: func.now()}, synchronize_session=False
    )
    db.commit()
    security_event("user_deactivated", str(user.id))
    if revoked_sessions:
        security_event("session_revoked", str(user.id))
