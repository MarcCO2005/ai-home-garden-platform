import uuid
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from services.orchestrator.runner import run_pipeline


def make_mock_db():
    db = AsyncMock()
    mock_run = MagicMock()
    mock_run.status = "pending"
    mock_run.checkpoint_data = None

    mock_result = MagicMock()
    mock_result.scalar_one.return_value = mock_run
    db.execute = AsyncMock(return_value=mock_result)
    db.commit = AsyncMock()
    db.add = MagicMock()  # synchronous in SQLAlchemy
    return db, mock_run


@pytest.mark.asyncio
async def test_runner_sets_status_running_then_completed():
    db, mock_run = make_mock_db()
    run_id = uuid.uuid4()

    with patch("services.orchestrator.nodes._emit", new_callable=AsyncMock):
        result = await run_pipeline(db, run_id, ["best tomato varieties"])

    assert mock_run.status == "completed"
    assert db.commit.call_count >= 2
    assert result["status"] == "completed"


@pytest.mark.asyncio
async def test_runner_stores_checkpoint_data():
    db, mock_run = make_mock_db()
    run_id = uuid.uuid4()

    with patch("services.orchestrator.nodes._emit", new_callable=AsyncMock):
        await run_pipeline(db, run_id, ["tomato varieties"])

    assert mock_run.checkpoint_data is not None
    assert "article_content" in mock_run.checkpoint_data


@pytest.mark.asyncio
async def test_runner_sets_failed_on_exception():
    db, mock_run = make_mock_db()
    run_id = uuid.uuid4()

    with patch(
        "services.orchestrator.runner.build_graph",
        side_effect=RuntimeError("graph exploded"),
    ):
        with pytest.raises(RuntimeError, match="graph exploded"):
            await run_pipeline(db, run_id, ["some keyword"])

    assert mock_run.status == "failed"
