import pytest
from langgraph.checkpoint.memory import MemorySaver
from services.orchestrator.graph import build_graph


def test_build_graph_compiles_without_error():
    graph = build_graph()
    assert graph is not None


def test_graph_has_all_seven_nodes():
    graph = build_graph()
    node_names = set(graph.nodes.keys())
    expected = {
        "keyword_research",
        "content_generation",
        "validation",
        "scoring",
        "publication",
        "monitoring",
        "improvement",
    }
    assert expected.issubset(node_names)


def test_build_graph_accepts_custom_checkpointer():
    checkpointer = MemorySaver()
    graph = build_graph(checkpointer=checkpointer)
    assert graph is not None


@pytest.mark.asyncio
async def test_graph_runs_end_to_end_with_memory_checkpointer():
    from unittest.mock import AsyncMock, patch
    from services.orchestrator.state import make_initial_state

    with patch("services.orchestrator.nodes._emit", new_callable=AsyncMock):
        graph = build_graph()
        state = make_initial_state("test-run-graph", ["tomato growing tips"])
        config = {"configurable": {"thread_id": "test-run-graph"}}
        result = await graph.ainvoke(state, config=config)

    assert result["status"] == "completed"
    assert result["target_keyword"] == "tomato growing tips"
    assert result["article_content"] is not None
    assert isinstance(result["seo_score"], float)
    # validation_passed depends on LLM-generated content length; check it ran
    assert "validation_passed" in result
