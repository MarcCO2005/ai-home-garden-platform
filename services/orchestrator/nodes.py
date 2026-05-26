import json
from pathlib import Path
from shared.logging.structured import get_logger
from shared.cache.redis import get_redis
from shared.scoring.engine import SeoScorer, QualityScorer
from shared.prompts.loader import PromptLoader
from services.orchestrator.state import ContentPipelineState
from services.orchestrator.llm import get_llm_client
from services.orchestrator.config import get_orchestrator_settings

logger = get_logger(__name__)
_loader = PromptLoader(Path(__file__).parent / "prompts")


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

    keywords = state["keywords"]
    settings = get_orchestrator_settings()

    try:
        llm = get_llm_client()
        messages = _loader.load_messages("keyword_research", keywords=", ".join(keywords))
        response = await llm.complete(model=settings.llm_model_fast, messages=messages)
        data = json.loads(response.content)
        target = data["target_keyword"]
        semantic = data.get("semantic_keywords", [])
    except Exception as exc:
        logger.warning("keyword_research.llm_failed", error=str(exc))
        target = keywords[0] if keywords else "home garden tips"
        semantic = []

    await _emit(wid, "keyword_research", "done", {"target_keyword": target})
    return {
        "target_keyword": target,
        "semantic_keywords": semantic,
        "status": "keyword_research_done",
    }


async def content_generation_node(state: ContentPipelineState) -> dict:
    wid = state["workflow_run_id"]
    await _emit(wid, "content_generation", "running")
    logger.info("node.content_generation.start", workflow_run_id=wid)

    kw = state.get("target_keyword") or "gardening"
    semantic = state.get("semantic_keywords") or []
    title = f"Complete Guide to {kw.title()}"
    slug = kw.lower().replace(" ", "-")[:80]
    settings = get_orchestrator_settings()

    try:
        llm = get_llm_client()
        messages = _loader.load_messages(
            "content_generation",
            target_keyword=kw,
            semantic_keywords=", ".join(semantic) if semantic else kw,
            title=title,
        )
        response = await llm.complete(
            model=settings.llm_model_content,
            messages=messages,
            max_tokens=4096,
            temperature=0.7,
        )
        content = response.content
    except Exception as exc:
        logger.warning("content_generation.llm_failed", error=str(exc))
        content = (
            f"# {title}\n\n"
            f"Growing {kw} successfully requires the right approach. "
            f"In this comprehensive guide we cover everything you need to know about {kw}. "
            f"Whether you are a beginner or experienced gardener, {kw} can transform your garden.\n\n"
            f"## Getting Started\n\nStart with quality soil and adequate sunlight.\n\n"
            f"## Common Mistakes\n\nAvoid overwatering and poor drainage.\n\n"
            f"## FAQ\n\n**Q: When to plant?** A: Spring is ideal.\n\n"
            f"## Conclusion\n\nWith the right approach, mastering {kw} is well within reach.\n"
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

    content = state.get("article_content") or ""
    title = state.get("article_title") or ""
    keyword = state.get("target_keyword") or ""
    words = content.split()

    errors: list[str] = []
    if not content:
        errors.append("No article content generated")
    elif len(words) < 200:
        errors.append(f"Content too short: {len(words)} words (minimum 200)")
    if not title:
        errors.append("No article title")
    if keyword and content and keyword.lower() not in content.lower():
        errors.append(f"Primary keyword '{keyword}' not found in content")

    passed = len(errors) == 0
    await _emit(wid, "validation", "done", {"passed": passed, "errors": errors})
    return {
        "validation_passed": passed,
        "errors": list(state.get("errors") or []) + errors,
        "status": "validation_done",
    }


async def scoring_node(state: ContentPipelineState) -> dict:
    wid = state["workflow_run_id"]
    await _emit(wid, "scoring", "running")
    logger.info("node.scoring.start", workflow_run_id=wid)

    content = state.get("article_content") or ""
    keyword = state.get("target_keyword") or ""
    title = state.get("article_title") or ""
    semantic = state.get("semantic_keywords") or []
    words = content.split()
    heading_count = content.count("\n#")
    has_faq = "FAQ" in content or "faq" in content.lower()

    seo_breakdown = SeoScorer().score(
        content=content,
        title=title,
        primary_keyword=keyword,
        semantic_keywords=semantic if semantic else ([keyword] if keyword else []),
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
    await _emit(wid, "publication", "done", {
        "title": state.get("article_title"),
        "slug": state.get("article_slug"),
        "seo_score": state.get("seo_score"),
        "quality_score": state.get("quality_score"),
    })
    return {"status": "published"}


async def monitoring_node(state: ContentPipelineState) -> dict:
    wid = state["workflow_run_id"]
    await _emit(wid, "monitoring", "running")
    logger.info(
        "node.monitoring.start",
        workflow_run_id=wid,
        seo_score=state.get("seo_score"),
        quality_score=state.get("quality_score"),
        validation_passed=state.get("validation_passed"),
    )
    await _emit(wid, "monitoring", "done", {
        "seo_score": state.get("seo_score"),
        "quality_score": state.get("quality_score"),
        "validation_passed": state.get("validation_passed"),
    })
    return {"status": "monitoring_done"}


async def improvement_node(state: ContentPipelineState) -> dict:
    wid = state["workflow_run_id"]
    await _emit(wid, "improvement", "running")
    logger.info("node.improvement.start", workflow_run_id=wid)

    settings = get_orchestrator_settings()
    seo = state.get("seo_score") or 0.0
    quality = state.get("quality_score") or 0.0
    needs_improvement = (
        seo < settings.seo_score_threshold or quality < settings.quality_score_threshold
    )

    if needs_improvement and state.get("article_content"):
        notes = []
        if seo < settings.seo_score_threshold:
            notes.append(f"SEO score {seo:.1f}/100 — improve keyword density and add structured headings")
        if quality < settings.quality_score_threshold:
            notes.append(f"Quality score {quality:.1f}/100 — expand content length and improve structure")

        try:
            llm = get_llm_client()
            messages = _loader.load_messages(
                "content_improvement",
                target_keyword=state.get("target_keyword") or "",
                seo_score=seo,
                quality_score=quality,
                improvement_notes="\n".join(f"- {n}" for n in notes),
                article_content=state.get("article_content") or "",
            )
            response = await llm.complete(
                model=settings.llm_model_content,
                messages=messages,
                max_tokens=4096,
            )
            await _emit(wid, "improvement", "done", {"improved": True})
            return {"article_content": response.content, "status": "completed"}
        except Exception as exc:
            logger.warning("improvement.llm_failed", error=str(exc))

    await _emit(wid, "improvement", "done", {"improved": False})
    return {"status": "completed"}
