from contextlib import asynccontextmanager
from fastapi import FastAPI
from shared.logging.structured import configure_logging, get_logger
from services.gateway.config import get_settings
from services.gateway.middleware.logging import RequestLoggingMiddleware
from services.gateway.routers import health, articles, workflows, ws

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    configure_logging(level=settings.log_level)
    logger.info("gateway.startup", env=settings.app_env, version=settings.version)
    yield
    logger.info("gateway.shutdown")


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="AI Home & Garden Platform API",
        version=settings.version,
        lifespan=lifespan,
    )
    app.add_middleware(RequestLoggingMiddleware)
    app.include_router(health.router)
    app.include_router(articles.router)
    app.include_router(workflows.router)
    app.include_router(ws.router)
    return app


app = create_app()
