from arq.connections import RedisSettings
from shared.db.session import AsyncSessionLocal
from shared.logging.structured import configure_logging, get_logger
from services.gateway.config import get_settings
from services.worker.jobs import run_content_pipeline

logger = get_logger(__name__)


async def on_startup(ctx: dict) -> None:
    settings = get_settings()
    configure_logging(level=settings.log_level)
    ctx["db_session_factory"] = AsyncSessionLocal
    logger.info("worker.startup")


async def on_shutdown(ctx: dict) -> None:
    logger.info("worker.shutdown")


class WorkerSettings:
    functions = [run_content_pipeline]
    redis_settings = RedisSettings.from_dsn(get_settings().redis_url)
    on_startup = on_startup
    on_shutdown = on_shutdown
    max_jobs = 10
    job_timeout = 600
