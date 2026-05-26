import json
from shared.logging.structured import get_logger
from shared.cache.redis import get_redis
from shared.scoring.engine import SeoScorer, QualityScorer
from services.orchestrator.state import ContentPipelineState

logger = get_logger(__name__)


async def _emit(workflow_run_id: str, agent: str, status: str, data: dict | None = None) -> None:
    try:
        redis = await get_redis()
        payload = json.dumps({
            "agent": agent,
            "status": status,
            "workflow_run_id": workflow_run_id,
            **(data or {}),
        })
        await redis.publish(f"agent_logs:{workflow_run_id}", payload)
    except Exception as exc:
        logger.warning("redis.publish.failed", agent=agent, error=str(exc))


async def keyword_research_node(state: ContentPipelineState) -> dict:
    wid = state["workflow_run_id"]
    await _emit(wid, "keyword_research", "running")
    logger.info("node.keyword_research.start", workflow_run_id=wid)
    target = state["keywords"][0] if state["keywords"] else "home garden tips"
    await _emit(wid, "keyword_research", "done", {"target_keyword": target})
    return {"target_keyword": target, "status": "keyword_research_done"}


async def content_generation_node(state: ContentPipelineState) -> dict:
    wid = state["workflow_run_id"]
    await _emit(wid, "content_generation", "running")
    logger.info("node.content_generation.start", workflow_run_id=wid)
    kw = state.get("target_keyword") or "gardening"
    title = f"Complete Guide to {kw.title()}"
    slug = kw.lower().replace(" ", "-")[:80]
    content = (
        f"# {title}\n\n"
        f"Growing {kw} successfully requires the right approach. "
        f"In this comprehensive guide we cover everything you need to know about {kw}. "
        f"Whether you are a beginner or experienced gardener, {kw} can transform your garden.\n\n"
        f"## Getting Started\n\nStart with quality soil and adequate sunlight.\n\n"
        f"## Common Mistakes\n\nAvoid overwatering and poor drainage.\n\n"
        f"## FAQ\n\n**Q: When to plant?** A: Spring is ideal.\n"
    )
    await _emit(wid, "content_generation", "done")
    return {
        "article_title": title,
        "article_slug": slug,
        "article_content": content,
        "status": "content_generated",
    }


async def validation_node(state: ContentPipelineState) -> dict:
    wid = state["workflow_run_id"]
    await _emit(wid, "validation", "running")
    logger.info("node.validation.start", workflow_run_id=wid)
    passed = bool(state.get("article_content"))
    await _emit(wid, "validation", "done", {"passed": passed})
    return {"validation_passed": passed, "status": "validation_done"}


async def scoring_node(state: ContentPipelineState) -> dict:
    wid = state["workflow_run_id"]
    await _emit(wid, "scoring", "running")
    logger.info("node.scoring.start", workflow_run_id=wid)
    content = state.get("article_content") or ""
    keyword = state.get("target_keyword") or ""
    title = state.get("article_title") or ""
    words = content.split()
    heading_count = content.count("\n#")
    has_faq = "FAQ" in content or "faq" in content.lower()
    seo_breakdown = SeoScorer().score(
        content=content,
        title=title,
        primary_keyword=keyword,
        semantic_keywords=[keyword] if keyword else [],
        has_faq=has_faq,
        has_internal_links=False,
        heading_count=heading_count,
        word_count=len(words),
    )
    content_lower = content.lower()
    quality_score_val = QualityScorer().score(
        word_count=len(words),
        reading_ease=65.0,
        has_intro=content_lower.startswith("#") or len(words) > 10,
        has_conclusion="conclusion" in content_lower or "summary" in content_lower,
    )
    await _emit(wid, "scoring", "done", {
        "seo_score": seo_breakdown.total,
        "quality_score": quality_score_val,
    })
    return {
        "seo_score": seo_breakdown.total,
        "quality_score": quality_score_val,
        "status": "scoring_done",
    }


async def publication_node(state: ContentPipelineState) -> dict:
    wid = state["workflow_run_id"]
    await _emit(wid, "publication", "running")
    logger.info("node.publication.start", workflow_run_id=wid)
    await _emit(wid, "publication", "done")
    return {"status": "published"}


async def monitoring_node(state: ContentPipelineState) -> dict:
    wid = state["workflow_run_id"]
    await _emit(wid, "monitoring", "running")
    logger.info("node.monitoring.start", workflow_run_id=wid)
    await _emit(wid, "monitoring", "done")
    return {"status": "monitoring_done"}


async def improvement_node(state: ContentPipelineState) -> dict:
    wid = state["workflow_run_id"]
    await _emit(wid, "improvement", "running")
    logger.info("node.improvement.start", workflow_run_id=wid)
    await _emit(wid, "improvement", "done")
    return {"status": "completed"}
