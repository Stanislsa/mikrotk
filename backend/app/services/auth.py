from __future__ import annotations

import logging
import secrets
from dataclasses import dataclass
from datetime import datetime, timezone
from uuid import UUID

from fastapi import HTTPException, Request, Response, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload, selectinload

from app.core.config import settings
from app.core.exceptions import ApiError
from app.core.logging import security_event
from app.models import Role, User, UserSession
from app.schemas.user import IdentityRead, LoginRequest
from app.security.passwords import hash_password, verify_password
from app.security.csrf import derive_session_csrf_token
from app.security.rate_limit import login_rate_limiter
from app.security.sessions import (
    clear_session_cookie, generate_session_token, hash_token,
    session_expiry, set_csrf_cookie, set_session_cookie,
)
from app.services.rbac import ROLE_DEFAULTS

logger = logging.getLogger(__name__)
_DUMMY_HASH = hash_password(secrets.token_urlsafe(32))


@dataclass(frozen=True)
class AuthenticatedPrincipal:
    user: User
    session: UserSession

    @property
    def permissions(self) -> frozenset[str]:
        return frozenset(permission.code for role in self.user.roles for permission in role.permissions)

    @property
    def roles(self) -> frozenset[str]:
        return frozenset(role.name for role in self.user.roles)


def identity_read(user: User) -> IdentityRead:
    permissions = sorted({permission.code for role in user.roles for permission in role.permissions})
    return IdentityRead(
        id=user.id, username=user.username, display_name=user.display_name, is_active=user.is_active,
        roles=sorted(role.name for role in user.roles), permissions=permissions,
    )


def authenticate_user(
    db: Session, credentials: LoginRequest, request: Request, response: Response
) -> tuple[IdentityRead, str]:
    ip = request.client.host if request.client else "unknown"
    username = credentials.username.strip().casefold()
    if login_rate_limiter.is_limited(ip, username):
        security_event("login_rate_limited")
        raise ApiError(429, "login_rate_limited", "Tentatives trop nombreuses. Réessayez plus tard.")

    user = db.scalar(
        select(User)
        .where(func.lower(User.username) == username)
        .options(selectinload(User.roles).selectinload(Role.permissions))
    )
    password_hash = user.password_hash if user else _DUMMY_HASH
    password_valid = verify_password(credentials.password, password_hash)
    if user is None or not user.is_active or not password_valid:
        login_rate_limiter.record_failure(ip, username)
        security_event("login_failure")
        raise ApiError(401, "invalid_credentials", "Nom d'utilisateur ou mot de passe invalide.")

    login_rate_limiter.clear_identity(ip, username)
    user.last_login_at = datetime.now(timezone.utc)
    raw_session_token = generate_session_token()
    raw_csrf_token = derive_session_csrf_token(raw_session_token)
    db.add(UserSession(
        user=user,
        session_token_hash=hash_token(raw_session_token),
        csrf_token_hash=hash_token(raw_csrf_token),
        expires_at=session_expiry(),
    ))
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ApiError(409, "session_conflict", "Impossible de créer la session.") from exc
    set_session_cookie(response, raw_session_token)
    set_csrf_cookie(response, raw_csrf_token)
    security_event("login_success", str(user.id))
    return identity_read(user), raw_csrf_token


def get_authenticated_principal(db: Session, request: Request) -> AuthenticatedPrincipal:
    raw_token = request.cookies.get(settings.session_cookie_name)
    if not raw_token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentification requise.")
    try:
        token_hash = hash_token(raw_token)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session invalide ou expirée.") from None
    session_record = db.scalar(
        select(UserSession)
        .where(UserSession.session_token_hash == token_hash)
        .options(selectinload(UserSession.user).selectinload(User.roles).selectinload(Role.permissions))
    )
    if (
        session_record is None
        or not session_record.is_active_at()
        or not session_record.user.is_active
        or session_record.user.suspended_at is not None
    ):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session invalide ou expirée.")
    return AuthenticatedPrincipal(user=session_record.user, session=session_record)


def revoke_session(db: Session, record: UserSession, *, event: str = "session_revoked") -> None:
    record.revoke()
    db.commit()
    security_event(event, str(record.user_id))
    db.refresh(record)


def revoke_all_user_sessions(db: Session, user_id: UUID, *, event: str = "user_suspended") -> int:
    """Révoque toutes les sessions actives d'un utilisateur."""
    from sqlalchemy import update

    result = db.execute(
        update(UserSession)
        .where(UserSession.user_id == user_id)
        .where(UserSession.revoked_at.is_(None))
        .where(UserSession.expires_at > func.now())
        .values(revoked_at=func.now())
    )
    db.commit()
    security_event(event, str(user_id), extra={"revoked_count": result.rowcount})
    return result.rowcount
