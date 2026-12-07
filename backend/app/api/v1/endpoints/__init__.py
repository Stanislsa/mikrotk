from app.api.v1.endpoints.health import router as health_router
from app.api.v1.endpoints.auth import router as auth_router
from app.api.v1.endpoints.users import router as users_router
from app.api.v1.endpoints.rbac import router as rbac_router
from app.api.v1.endpoints.routers import router as routers_router
from app.api.v1.endpoints.interfaces import router as interfaces_router
from app.api.v1.endpoints.internal_radius import router as internal_radius_router

__all__ = ["health_router", "auth_router", "users_router", "rbac_router", "routers_router", "interfaces_router", "internal_radius_router"]
