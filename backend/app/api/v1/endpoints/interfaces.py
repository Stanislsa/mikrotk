from uuid import UUID

from fastapi import APIRouter, Depends, Path
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.router import InterfaceActionResult, InterfaceRead
from app.security.dependencies import require_authenticated_csrf, require_permission
from app.services.routers import RouterService

router = APIRouter(prefix="/routers/{router_id}/interfaces", tags=["Interfaces"])


@router.get("", response_model=list[InterfaceRead], summary="Lister les interfaces d'un routeur")
async def list_interfaces(
    router_id: UUID,
    _: object = Depends(require_permission("router.config.read")),
    db: Session = Depends(get_db),
) -> list[dict]:
    return await RouterService(db).get_interfaces(router_id)


@router.post("/{name}/enable", response_model=InterfaceActionResult, summary="Activer une interface")
async def enable_interface(
    router_id: UUID,
    name: str = Path(min_length=1, max_length=64),
    _: None = Depends(require_authenticated_csrf),
    __: object = Depends(require_permission("router.config.write")),
    db: Session = Depends(get_db),
) -> dict:
    return await RouterService(db).set_interface_enabled(router_id, name, True)


@router.post("/{name}/disable", response_model=InterfaceActionResult, summary="Désactiver une interface")
async def disable_interface(
    router_id: UUID,
    name: str = Path(min_length=1, max_length=64),
    _: None = Depends(require_authenticated_csrf),
    __: object = Depends(require_permission("router.config.write")),
    db: Session = Depends(get_db),
) -> dict:
    return await RouterService(db).set_interface_enabled(router_id, name, False)
