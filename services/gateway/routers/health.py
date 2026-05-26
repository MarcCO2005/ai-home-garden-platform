from fastapi import APIRouter, Depends
from services.gateway.config import get_settings
from services.gateway.dependencies import require_api_key

router = APIRouter(tags=["health"])


@router.get("/health")
async def health_check():
    settings = get_settings()
    return {"status": "ok", "version": settings.version, "env": settings.app_env}


@router.get("/health/secure", dependencies=[Depends(require_api_key)])
async def health_secure():
    return {"status": "ok", "authenticated": True}
