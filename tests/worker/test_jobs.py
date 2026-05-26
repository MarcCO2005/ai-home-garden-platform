import uuid
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from services.worker.jobs import run_content_pipeline


def test_worker_settings_declares_run_content_pipeline():
    from services.worker.settings import WorkerSettings
    fn_names = [f.__name__ for f in WorkerSettings.functions]
    assert "run_content_pipeline" in fn_names


def test_worker_settings_has_redis_settings():
    from services.worker.settings import WorkerSettings
    assert WorkerSettings.redis_settings is not None


def make_ctx():
    mock_db = AsyncMock()
    mock_db.__aenter__ = AsyncMock(return_value=mock_db)
    mock_db.__aexit__ = AsyncMock(return_value=False)
    factory = MagicMock(return_value=mock_db)
    return {"db_session_factory": factory}, mock_db


@pytest.mark.asyncio
async def test_job_calls_run_pipeline_with_correct_args():
    ctx, mock_db = make_ctx()
    run_id = uuid.uuid4()

    with patch("services.worker.jobs.run_pipeline", new_callable=AsyncMock) as mock_run:
        mock_run.return_value = {"status": "completed"}
        result = await run_content_pipeline(ctx, str(run_id), ["best tomato varieties"])

    mock_run.assert_called_once_with(mock_db, run_id, ["best tomato varieties"])
    assert result["status"] == "completed"


@pytest.mark.asyncio
async def test_job_converts_string_uuid_to_uuid_object():
    ctx, _ = make_ctx()
    run_id = uuid.uuid4()
    captured = {}

    async def capture(db, workflow_run_id, keywords):
        captured["workflow_run_id"] = workflow_run_id
        return {"status": "completed"}

    with patch("services.worker.jobs.run_pipeline", side_effect=capture):
        await run_content_pipeline(ctx, str(run_id), [])

    assert isinstance(captured["workflow_run_id"], uuid.UUID)
    assert captured["workflow_run_id"] == run_id


@pytest.mark.asyncio
async def test_job_propagates_pipeline_exception():
    ctx, _ = make_ctx()
    run_id = uuid.uuid4()

    with patch("services.worker.jobs.run_pipeline", new_callable=AsyncMock) as mock_run:
        mock_run.side_effect = RuntimeError("pipeline failed")
        with pytest.raises(RuntimeError, match="pipeline failed"):
            await run_content_pipeline(ctx, str(run_id), ["keyword"])
