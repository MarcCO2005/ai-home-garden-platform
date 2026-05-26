import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from shared.db.models import WorkflowRun, Article, AgentLog
from shared.logging.structured import get_logger
from services.orchestrator.graph import build_graph
from services.orchestrator.state import ContentPipelineState, make_initial_state

logger = get_logger(__name__)


async def run_pipeline(
    db: AsyncSession,
    workflow_run_id: uuid.UUID,
    keywords: list[str],
) -> ContentPipelineState:
    result = await db.execute(select(WorkflowRun).where(WorkflowRun.id == workflow_run_id))
    run = result.scalar_one()

    run.status = "running"
    await db.commit()

    logger.info("pipeline.start", workflow_run_id=str(workflow_run_id), keywords=keywords)
    config = {"configurable": {"thread_id": str(workflow_run_id)}}
    initial_state = make_initial_state(
        workflow_run_id=str(workflow_run_id),
        keywords=keywords,
    )

    try:
        graph = build_graph()
        final_state = await graph.ainvoke(initial_state, config=config)
        run.status = "completed"
        run.checkpoint_data = {k: v for k, v in final_state.items() if k != "workflow_run_id"}

        await _persist_results(db, workflow_run_id, final_state)
        logger.info("pipeline.complete", workflow_run_id=str(workflow_run_id))
    except Exception as exc:
        run.status = "failed"
        run.checkpoint_data = {"error": str(exc)}
        logger.error("pipeline.failed", workflow_run_id=str(workflow_run_id), error=str(exc))
        raise
    finally:
        await db.commit()

    return final_state


async def _persist_results(
    db: AsyncSession,
    workflow_run_id: uuid.UUID,
    state: ContentPipelineState,
) -> None:
    content = state.get("article_content")
    title = state.get("article_title")
    if not content or not title:
        return

    slug = state.get("article_slug") or title.lower().replace(" ", "-")[:80]
    article = Article(
        title=title,
        slug=slug,
        content=content,
        status="published",
        seo_score=state.get("seo_score"),
        quality_score=state.get("quality_score"),
    )
    db.add(article)

    word_count = len(content.split())
    agent_log = AgentLog(
        workflow_run_id=workflow_run_id,
        agent_name="content_pipeline",
        score=state.get("seo_score"),
        output_data={
            "seo_score": state.get("seo_score"),
            "quality_score": state.get("quality_score"),
            "word_count": word_count,
            "validation_passed": state.get("validation_passed"),
            "target_keyword": state.get("target_keyword"),
        },
    )
    db.add(agent_log)
