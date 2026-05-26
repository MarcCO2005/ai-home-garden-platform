import uuid
import pytest
from datetime import datetime
from httpx import AsyncClient
from unittest.mock import AsyncMock, MagicMock, patch

API_KEY = "dev-secret-key"
HEADERS = {"X-API-Key": API_KEY}


def make_mock_run(**kwargs):
    run = MagicMock()
    run.id = kwargs.get("id", uuid.uuid4())
    run.graph_name = kwargs.get("graph_name", "content_pipeline")
    run.status = kwargs.get("status", "pending")
    run.checkpoint_data = kwargs.get("checkpoint_data", None)
    run.started_at = kwargs.get("started_at", None)
    run.completed_at = kwargs.get("completed_at", None)
    run.created_at = kwargs.get("created_at", datetime.utcnow())
    return run


@pytest.mark.asyncio
async def test_list_workflow_runs_returns_200(client: AsyncClient):
    with patch("services.gateway.routers.workflows.select_runs", new_callable=AsyncMock) as mock_sel:
        mock_sel.return_value = []
        response = await client.get("/workflows", headers=HEADERS)
    assert response.status_code == 200
    assert isinstance(response.json(), list)


@pytest.mark.asyncio
async def test_create_workflow_run_returns_201(client: AsyncClient):
    mock_run = make_mock_run()
    with patch("services.gateway.routers.workflows.insert_run", new_callable=AsyncMock) as mock_ins:
        mock_ins.return_value = mock_run
        response = await client.post(
            "/workflows",
            json={"graph_name": "content_pipeline"},
            headers=HEADERS,
        )
    assert response.status_code == 201
    assert response.json()["graph_name"] == "content_pipeline"


@pytest.mark.asyncio
async def test_get_workflow_run_not_found_returns_404(client: AsyncClient):
    with patch("services.gateway.routers.workflows.get_run_by_id", new_callable=AsyncMock) as mock_get:
        mock_get.return_value = None
        response = await client.get(f"/workflows/{uuid.uuid4()}", headers=HEADERS)
    assert response.status_code == 404
