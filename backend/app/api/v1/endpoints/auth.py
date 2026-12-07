from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.config import settings
from app.core.database import get_db
from app.core.logging import security_event
from app.models import UserSession
from app.schemas.session import SessionSummary
from app.schemas.user import IdentityRead, LoginRequest, LoginResponse
from app.security.csrf import create_preauth_csrf_token, derive_session_csrf_token
from app.security.dependencies import (
    get_authenticated_principal_dependency,
    require_authenticated_csrf,
    require_preauth_csrf,
)
from app.security.sessions import clear_session_cookie, hash_token, set_csrf_cookie, verify_token
from app.services.auth import (
    AuthenticatedPrincipal, authenticate_user, identity_read, revoke_session,
)

router = APIRouter(prefix="/auth", tags=["Authentification"])


@router.get("/csrf", summary="Obtenir un jeton CSRF pré-authentification")
def issue_csrf(
    request: Request, response: Response, db: Session = Depends(get_db)
) -> dict[str, str]:
    token = None
    raw_session = request.cookies.get(settings.session_cookie_name)
    if raw_session:
        try:
            session_hash = hash_token(raw_session)
        except ValueError:
            session_hash = None
        record = db.scalar(
            select(UserSession).where(UserSession.session_token_hash == session_hash)
            .options(selectinload(UserSession.user))
        ) if session_hash is not None else None
        if record is not None and record.is_active_at() and record.user.is_active:
            token = derive_session_csrf_token(raw_session)
            if not verify_token(token, record.csrf_token_hash):
                record.csrf_token_hash = hash_token(token)
                db.commit()
    token = token or create_preauth_csrf_token()
    set_csrf_cookie(response, token)
    return {"csrf_token": token}


@router.post("/login", response_model=LoginResponse, summary="Ouvrir une session")
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    _: None = Depends(require_preauth_csrf),
    db: Session = Depends(get_db),
) -> LoginResponse:
    user, csrf_token = authenticate_user(db, payload, request, response)
    return LoginResponse(user=user, csrf_token=csrf_token)


@router.post("/logout", status_code=204, summary="Fermer la session courante")
def logout(
    response: Response,
    principal: AuthenticatedPrincipal = Depends(get_authenticated_principal_dependency),
    _: None = Depends(require_authenticated_csrf),
    db: Session = Depends(get_db),
) -> Response:
    revoke_session(db, principal.session, event="logout")
    clear_session_cookie(response)
    response.status_code = 204
    response.body = b""
    return response


@router.get("/me", response_model=IdentityRead, summary="Identité et permissions effectives")
def me(principal: AuthenticatedPrincipal = Depends(get_authenticated_principal_dependency)) -> IdentityRead:
    return identity_read(principal.user)


@router.get("/sessions", response_model=list[SessionSummary], summary="Lister les sessions personnelles")
def list_sessions(
    principal: AuthenticatedPrincipal = Depends(get_authenticated_principal_dependency),
    db: Session = Depends(get_db),
) -> list[SessionSummary]:
    records = db.scalars(
        select(UserSession).where(UserSession.user_id == principal.user.id)
        .order_by(UserSession.created_at.desc())
    ).all()
    return [
        SessionSummary(
            id=record.id, user_id=record.user_id, expires_at=record.expires_at,
            created_at=record.created_at, last_activity_at=record.last_activity_at,
            revoked_at=record.revoked_at, is_current=record.id == principal.session.id,
        )
        for record in records
    ]


@router.delete("/sessions/{session_id}", status_code=204, summary="Révoquer une session")
def revoke_user_session(
    session_id: UUID,
    response: Response,
    principal: AuthenticatedPrincipal = Depends(get_authenticated_principal_dependency),
    _: None = Depends(require_authenticated_csrf),
    db: Session = Depends(get_db),
) -> Response:
    record = db.get(UserSession, session_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Session introuvable.")
    if record.user_id != principal.user.id and "sessions.manage" not in principal.permissions:
        raise HTTPException(status_code=403, detail="Permission insuffisante.")
    is_current = record.id == principal.session.id
    revoke_session(db, record)
    if is_current:
        clear_session_cookie(response)
    response.status_code = 204
    response.body = b""
    return response
