from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models import Router
from app.schemas.router import RouterConnectionResult, RouterCreate, RouterRead, RouterSystemInfo, RouterUpdate
from app.security.dependencies import require_authenticated_csrf, require_permission
from app.services.routers import RouterService

router = APIRouter(prefix="/routers", tags=["Routeurs"])


@router.get("", response_model=list[RouterRead], summary="Lister les routeurs")
def list_routers(
    search: str | None = Query(default=None, max_length=100),
    _: object = Depends(require_permission("routers.read")),
    db: Session = Depends(get_db),
) -> list[Router]:
    return RouterService(db).list_routers(search=search)


@router.post("", response_model=RouterRead, status_code=status.HTTP_201_CREATED, summary="Ajouter un routeur")
def create_router(
    payload: RouterCreate,
    _: None = Depends(require_authenticated_csrf),
    __: object = Depends(require_permission("routers.manage")),
    db: Session = Depends(get_db),
) -> Router:
    return RouterService(db).create_router(payload)


@router.get("/{router_id}", response_model=RouterRead, summary="Lire un routeur")
def get_router(
    router_id: UUID,
    _: object = Depends(require_permission("routers.read")),
    db: Session = Depends(get_db),
) -> Router:
    return RouterService(db).get_router(router_id)


@router.patch("/{router_id}", response_model=RouterRead, summary="Modifier un routeur")
def update_router(
    router_id: UUID,
    payload: RouterUpdate,
    _: None = Depends(require_authenticated_csrf),
    __: object = Depends(require_permission("routers.manage")),
    db: Session = Depends(get_db),
) -> Router:
    return RouterService(db).update_router(router_id, payload)


@router.delete("/{router_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Supprimer un routeur")
def delete_router(
    router_id: UUID,
    response: Response,
    _: None = Depends(require_authenticated_csrf),
    __: object = Depends(require_permission("routers.manage")),
    db: Session = Depends(get_db),
) -> Response:
    RouterService(db).delete_router(router_id)
    response.status_code = status.HTTP_204_NO_CONTENT
    response.body = b""
    return response


@router.post("/{router_id}/test-connection", response_model=RouterConnectionResult, summary="Tester la connexion")
async def test_router_connection(
    router_id: UUID,
    _: None = Depends(require_authenticated_csrf),
    __: object = Depends(require_permission("routers.manage")),
    db: Session = Depends(get_db),
) -> dict:
    return await RouterService(db).test_connection(router_id)


@router.get("/{router_id}/system-info", response_model=RouterSystemInfo, summary="Lire les informations système")
async def router_system_info(
    router_id: UUID,
    _: object = Depends(require_permission("routers.read")),
    db: Session = Depends(get_db),
) -> dict:
    return await RouterService(db).get_system_info(router_id)
