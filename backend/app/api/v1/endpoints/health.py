from fastapi import APIRouter

router = APIRouter(tags=["Santé"])


@router.get("/health")
def health() -> dict[str, str]:
    """État minimal du processus API; ne sonde pas PostgreSQL."""
    return {"status": "ok", "service": "mikrotik-manager-api"}
