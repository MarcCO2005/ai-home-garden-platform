from fastapi import APIRouter
from services.gateway.config import get_settings

router = APIRouter(tags=["health"])


@router.get("/health")
async def health_check():
    settings = get_settings()
    return {"status": "ok", "version": settings.version, "env": settings.app_env}
