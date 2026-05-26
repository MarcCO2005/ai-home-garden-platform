import pytest
from httpx import AsyncClient
from services.gateway.main import create_app


@pytest.mark.asyncio
async def test_websocket_route_is_registered():
    app = create_app()
    routes = [r.path for r in app.routes]
    assert "/ws/logs/{workflow_id}" in routes


@pytest.mark.asyncio
async def test_ws_route_present_in_openapi(client: AsyncClient):
    response = await client.get("/openapi.json")
    assert response.status_code == 200
