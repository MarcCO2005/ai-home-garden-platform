import uuid
from shared.logging.structured import get_logger
from services.orchestrator.runner import run_pipeline

logger = get_logger(__name__)


async def run_content_pipeline(ctx: dict, workflow_run_id_str: str, keywords: list[str]) -> dict:
    workflow_run_id = uuid.UUID(workflow_run_id_str)
    logger.info("worker.job.start", workflow_run_id=workflow_run_id_str, keywords=keywords)
    async with ctx["db_session_factory"]() as db:
        final_state = await run_pipeline(db, workflow_run_id, keywords)
    logger.info("worker.job.done", workflow_run_id=workflow_run_id_str, status=final_state.get("status"))
    return {"status": final_state.get("status"), "workflow_run_id": workflow_run_id_str}
