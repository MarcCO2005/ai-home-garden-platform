import pytest
from sqlalchemy import select
from shared.db.models import Article, Keyword, WorkflowRun, AgentLog, SeoScore


@pytest.mark.asyncio
async def test_create_article(db_session):
    article = Article(
        title="Best Tomato Varieties",
        slug="best-tomato-varieties",
        content="Full article content here.",
        status="draft",
    )
    db_session.add(article)
    await db_session.commit()
    await db_session.refresh(article)

    assert article.id is not None
    assert article.status == "draft"
    assert article.seo_score is None


@pytest.mark.asyncio
async def test_article_keyword_relationship(db_session):
    article = Article(
        title="Garden Pests Guide",
        slug="garden-pests-guide",
        content="Content.",
        status="draft",
    )
    db_session.add(article)
    await db_session.flush()

    keyword = Keyword(
        keyword="garden pests",
        volume=5400,
        difficulty=42,
        article_id=article.id,
    )
    db_session.add(keyword)
    await db_session.commit()

    result = await db_session.execute(
        select(Keyword).where(Keyword.article_id == article.id)
    )
    kw = result.scalar_one()
    assert kw.keyword == "garden pests"


@pytest.mark.asyncio
async def test_create_workflow_run(db_session):
    run = WorkflowRun(
        graph_name="content_creation",
        status="running",
        checkpoint_data={"step": "writing"},
    )
    db_session.add(run)
    await db_session.commit()
    await db_session.refresh(run)

    assert run.id is not None
    assert run.graph_name == "content_creation"
