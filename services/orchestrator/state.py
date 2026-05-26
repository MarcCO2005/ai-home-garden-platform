from typing import TypedDict, Optional


class ContentPipelineState(TypedDict):
    workflow_run_id: str
    keywords: list[str]
    target_keyword: Optional[str]
    semantic_keywords: list[str]
    article_title: Optional[str]
    article_content: Optional[str]
    article_slug: Optional[str]
    seo_score: Optional[float]
    quality_score: Optional[float]
    validation_passed: bool
    status: str
    errors: list[str]


def make_initial_state(workflow_run_id: str, keywords: list[str]) -> ContentPipelineState:
    return ContentPipelineState(
        workflow_run_id=workflow_run_id,
        keywords=keywords,
        target_keyword=None,
        semantic_keywords=[],
        article_title=None,
        article_content=None,
        article_slug=None,
        seo_score=None,
        quality_score=None,
        validation_passed=False,
        status="started",
        errors=[],
    )
