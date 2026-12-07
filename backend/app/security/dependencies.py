from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from fastapi import Cookie, Depends, Header, HTTPException, Request, status
from fastapi.security import APIKeyCookie
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.models import User
from app.security.csrf import verify_preauth_csrf_token
from app.security.sessions import validate_csrf_token, validate_session_csrf_token
from app.services.auth import AuthenticatedPrincipal, get_authenticated_principal

CSRF_HEADER = "X-CSRF-Token"
session_cookie_scheme = APIKeyCookie(
    name=settings.session_cookie_name, scheme_name="SessionCookie", auto_error=False
)


def _validate_origin(request: Request) -> None:
    origin = request.headers.get("origin")
    if origin is not None and origin not in settings.cors_origins:
        raise HTTPException(status_code=403, detail="Origine interdite.")


def require_preauth_csrf(
    request: Request,
    csrf_cookie: str | None = Cookie(default=None, alias=f"{settings.session_cookie_name}_csrf"),
    csrf_header: str | None = Header(default=None, alias=CSRF_HEADER),
) -> None:
    _validate_origin(request)
    cookie, header = csrf_cookie, csrf_header
    if not validate_csrf_token(cookie, header) or not verify_preauth_csrf_token(header):
        raise HTTPException(status_code=403, detail="Jeton CSRF invalide.")


def get_authenticated_principal_dependency(
    request: Request,
    _: str | None = Depends(session_cookie_scheme),
    db: Session = Depends(get_db),
) -> AuthenticatedPrincipal:
    return get_authenticated_principal(db, request)


def require_authenticated_csrf(
    request: Request,
    csrf_cookie: str | None = Cookie(default=None, alias=f"{settings.session_cookie_name}_csrf"),
    csrf_header: str | None = Header(default=None, alias=CSRF_HEADER),
    principal: AuthenticatedPrincipal = Depends(get_authenticated_principal_dependency),
) -> None:
    _validate_origin(request)
    cookie, header = csrf_cookie, csrf_header
    if (
        not validate_csrf_token(cookie, header)
        or not validate_session_csrf_token(header, principal.session.csrf_token_hash)
    ):
        raise HTTPException(status_code=403, detail="Jeton CSRF invalide.")


def get_active_user(principal: AuthenticatedPrincipal = Depends(get_authenticated_principal_dependency)) -> User:
    if not principal.user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Compte désactivé.")
    return principal.user


def require_permission(permission: str) -> Callable:
    def dependency(principal: AuthenticatedPrincipal = Depends(get_authenticated_principal_dependency)) -> AuthenticatedPrincipal:
        if permission not in principal.permissions:
            raise HTTPException(status_code=403, detail="Permission insuffisante.")
        return principal
    dependency.__name__ = f"require_permission_{permission.replace('.', '_')}"
    return dependency


def require_role(role: str) -> Callable:
    def dependency(principal: AuthenticatedPrincipal = Depends(get_authenticated_principal_dependency)) -> AuthenticatedPrincipal:
        if role not in principal.roles:
            raise HTTPException(status_code=403, detail="Rôle insuffisant.")
        return principal
    dependency.__name__ = f"require_role_{role}"
    return dependency
