import pytest
from unittest.mock import AsyncMock, patch
from services.orchestrator.state import make_initial_state
from services.orchestrator import nodes


@pytest.fixture
def base_state():
    return make_initial_state("run-001", ["best tomato varieties"])


@pytest.mark.asyncio
async def test_keyword_research_node_sets_target_keyword(base_state):
    with patch("services.orchestrator.nodes._emit", new_callable=AsyncMock):
        result = await nodes.keyword_research_node(base_state)
    assert result["target_keyword"] == "best tomato varieties"
    assert result["status"] == "keyword_research_done"


@pytest.mark.asyncio
async def test_content_generation_node_sets_article_fields(base_state):
    base_state["target_keyword"] = "best tomato varieties"
    with patch("services.orchestrator.nodes._emit", new_callable=AsyncMock):
        result = await nodes.content_generation_node(base_state)
    assert result["article_title"] is not None
    assert result["article_content"] is not None
    assert result["article_slug"] is not None
    assert result["status"] == "content_generated"


@pytest.mark.asyncio
async def test_validation_node_passes_when_content_present(base_state):
    base_state["article_content"] = "Some article content here."
    with patch("services.orchestrator.nodes._emit", new_callable=AsyncMock):
        result = await nodes.validation_node(base_state)
    assert result["validation_passed"] is True
    assert result["status"] == "validation_done"


@pytest.mark.asyncio
async def test_scoring_node_returns_float_scores(base_state):
    base_state["article_content"] = "Best tomato varieties for your home garden. Tomato growing tips."
    base_state["target_keyword"] = "best tomato varieties"
    base_state["article_title"] = "Best Tomato Varieties"
    with patch("services.orchestrator.nodes._emit", new_callable=AsyncMock):
        result = await nodes.scoring_node(base_state)
    assert isinstance(result["seo_score"], float)
    assert isinstance(result["quality_score"], float)
    assert 0.0 <= result["seo_score"] <= 100.0
    assert 0.0 <= result["quality_score"] <= 100.0


@pytest.mark.asyncio
async def test_emit_publishes_to_redis():
    mock_redis = AsyncMock()
    mock_redis.publish = AsyncMock()
    with patch("services.orchestrator.nodes.get_redis", new_callable=AsyncMock, return_value=mock_redis):
        await nodes._emit("run-001", "keyword_research", "running")
    mock_redis.publish.assert_called_once()
    channel, payload = mock_redis.publish.call_args[0]
    assert channel == "agent_logs:run-001"
    assert "keyword_research" in payload
