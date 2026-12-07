from fastapi import APIRouter

from app.api.v1.endpoints import (
    auth_router, health_router, interfaces_router, internal_radius_router, rbac_router,
    routers_router, users_router,
)

api_router = APIRouter()
api_router.include_router(health_router)
api_router.include_router(auth_router)
api_router.include_router(users_router)
api_router.include_router(rbac_router)
api_router.include_router(routers_router)
api_router.include_router(interfaces_router)
api_router.include_router(internal_radius_router)
