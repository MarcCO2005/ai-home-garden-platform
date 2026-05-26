import pytest
from services.orchestrator.state import ContentPipelineState, make_initial_state


def test_make_initial_state_returns_required_keys():
    state = make_initial_state(
        workflow_run_id="abc-123",
        keywords=["best tomato varieties"],
    )
    assert state["workflow_run_id"] == "abc-123"
    assert state["keywords"] == ["best tomato varieties"]
    assert state["target_keyword"] is None
    assert state["article_content"] is None
    assert state["seo_score"] is None
    assert state["quality_score"] is None
    assert state["validation_passed"] is False
    assert state["status"] == "started"
    assert state["semantic_keywords"] == []
    assert state["errors"] == []
