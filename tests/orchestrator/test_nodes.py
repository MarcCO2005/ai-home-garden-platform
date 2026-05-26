import json
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from services.orchestrator.state import make_initial_state
from services.orchestrator import nodes


@pytest.fixture
def base_state():
    return make_initial_state("run-001", ["best tomato varieties"])


def make_mock_llm(content: str) -> MagicMock:
    llm = MagicMock()
    mock_response = MagicMock()
    mock_response.content = content
    llm.complete = AsyncMock(return_value=mock_response)
    return llm


# --- keyword_research_node ---

@pytest.mark.asyncio
async def test_keyword_research_node_sets_target_keyword(base_state):
    with patch("services.orchestrator.nodes._emit", new_callable=AsyncMock):
        result = await nodes.keyword_research_node(base_state)
    assert result["target_keyword"] == "best tomato varieties"
    assert result["status"] == "keyword_research_done"


@pytest.mark.asyncio
async def test_keyword_research_node_uses_llm_when_available(base_state):
    llm_response = json.dumps({
        "target_keyword": "best tomato varieties for small gardens",
        "semantic_keywords": ["cherry tomatoes", "heirloom tomatoes", "container tomatoes"],
        "rationale": "High volume, low competition",
    })
    mock_llm = make_mock_llm(llm_response)
    with patch("services.orchestrator.nodes._emit", new_callable=AsyncMock):
        with patch("services.orchestrator.nodes.get_llm_client", return_value=mock_llm):
            result = await nodes.keyword_research_node(base_state)
    assert result["target_keyword"] == "best tomato varieties for small gardens"
    assert "cherry tomatoes" in result["semantic_keywords"]
    assert result["status"] == "keyword_research_done"


@pytest.mark.asyncio
async def test_keyword_research_node_falls_back_on_llm_error(base_state):
    mock_llm = MagicMock()
    mock_llm.complete = AsyncMock(side_effect=RuntimeError("no api key"))
    with patch("services.orchestrator.nodes._emit", new_callable=AsyncMock):
        with patch("services.orchestrator.nodes.get_llm_client", return_value=mock_llm):
            result = await nodes.keyword_research_node(base_state)
    assert result["target_keyword"] == "best tomato varieties"
    assert result["status"] == "keyword_research_done"


# --- content_generation_node ---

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
async def test_content_generation_node_uses_llm_content(base_state):
    base_state["target_keyword"] = "best tomato varieties"
    base_state["semantic_keywords"] = ["cherry tomatoes", "heirloom tomatoes"]
    llm_content = "# Best Tomato Varieties\n\nGrowing the best tomato varieties requires care.\n\n## FAQ\n\n**Q: When to plant?** A: Spring.\n\n## Conclusion\n\nEnjoy your tomatoes."
    mock_llm = make_mock_llm(llm_content)
    with patch("services.orchestrator.nodes._emit", new_callable=AsyncMock):
        with patch("services.orchestrator.nodes.get_llm_client", return_value=mock_llm):
            result = await nodes.content_generation_node(base_state)
    assert result["article_content"] == llm_content
    assert result["status"] == "content_generated"


@pytest.mark.asyncio
async def test_content_generation_node_falls_back_on_llm_error(base_state):
    base_state["target_keyword"] = "tomato growing"
    mock_llm = MagicMock()
    mock_llm.complete = AsyncMock(side_effect=RuntimeError("timeout"))
    with patch("services.orchestrator.nodes._emit", new_callable=AsyncMock):
        with patch("services.orchestrator.nodes.get_llm_client", return_value=mock_llm):
            result = await nodes.content_generation_node(base_state)
    assert "tomato growing" in result["article_content"].lower()
    assert result["status"] == "content_generated"


# --- validation_node ---

@pytest.mark.asyncio
async def test_validation_node_passes_when_content_present(base_state):
    base_state["article_title"] = "Best Tomato Varieties Guide"
    base_state["target_keyword"] = "best tomato varieties"
    base_state["article_content"] = "best tomato varieties " + ("Growing tomatoes in your garden is rewarding. " * 50)
    with patch("services.orchestrator.nodes._emit", new_callable=AsyncMock):
        result = await nodes.validation_node(base_state)
    assert result["validation_passed"] is True
    assert result["status"] == "validation_done"


@pytest.mark.asyncio
async def test_validation_node_fails_when_content_missing(base_state):
    base_state["article_content"] = None
    with patch("services.orchestrator.nodes._emit", new_callable=AsyncMock):
        result = await nodes.validation_node(base_state)
    assert result["validation_passed"] is False
    assert len(result["errors"]) > 0


@pytest.mark.asyncio
async def test_validation_node_fails_when_content_too_short(base_state):
    base_state["article_content"] = "Too short."
    with patch("services.orchestrator.nodes._emit", new_callable=AsyncMock):
        result = await nodes.validation_node(base_state)
    assert result["validation_passed"] is False
    assert any("short" in e for e in result["errors"])


@pytest.mark.asyncio
async def test_validation_node_fails_when_keyword_missing(base_state):
    base_state["article_content"] = "This is a long article about growing plants. " * 20
    base_state["article_title"] = "Best Plants Guide"
    base_state["target_keyword"] = "exotic orchids"
    with patch("services.orchestrator.nodes._emit", new_callable=AsyncMock):
        result = await nodes.validation_node(base_state)
    assert result["validation_passed"] is False
    assert any("exotic orchids" in e for e in result["errors"])


# --- scoring_node ---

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
async def test_scoring_node_uses_semantic_keywords(base_state):
    base_state["article_content"] = "Growing cherry tomatoes and heirloom tomatoes is rewarding."
    base_state["target_keyword"] = "tomato varieties"
    base_state["semantic_keywords"] = ["cherry tomatoes", "heirloom tomatoes"]
    base_state["article_title"] = "Tomato Varieties Guide"
    with patch("services.orchestrator.nodes._emit", new_callable=AsyncMock):
        result = await nodes.scoring_node(base_state)
    assert isinstance(result["seo_score"], float)


# --- improvement_node ---

@pytest.mark.asyncio
async def test_improvement_node_skips_when_scores_high(base_state):
    base_state["seo_score"] = 75.0
    base_state["quality_score"] = 65.0
    base_state["article_content"] = "Good content."
    with patch("services.orchestrator.nodes._emit", new_callable=AsyncMock):
        result = await nodes.improvement_node(base_state)
    assert result["status"] == "completed"


@pytest.mark.asyncio
async def test_improvement_node_calls_llm_when_scores_low(base_state):
    base_state["seo_score"] = 30.0
    base_state["quality_score"] = 25.0
    base_state["target_keyword"] = "best tomato varieties"
    base_state["article_content"] = "Short article about tomatoes."
    improved = "# Best Tomato Varieties\n\nImproved content here. " * 50
    mock_llm = make_mock_llm(improved)
    with patch("services.orchestrator.nodes._emit", new_callable=AsyncMock):
        with patch("services.orchestrator.nodes.get_llm_client", return_value=mock_llm):
            result = await nodes.improvement_node(base_state)
    assert result["article_content"] == improved
    assert result["status"] == "completed"


@pytest.mark.asyncio
async def test_improvement_node_falls_back_on_llm_error(base_state):
    base_state["seo_score"] = 20.0
    base_state["quality_score"] = 15.0
    base_state["article_content"] = "Some content."
    mock_llm = MagicMock()
    mock_llm.complete = AsyncMock(side_effect=RuntimeError("api error"))
    with patch("services.orchestrator.nodes._emit", new_callable=AsyncMock):
        with patch("services.orchestrator.nodes.get_llm_client", return_value=mock_llm):
            result = await nodes.improvement_node(base_state)
    assert result["status"] == "completed"


# --- _emit ---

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
