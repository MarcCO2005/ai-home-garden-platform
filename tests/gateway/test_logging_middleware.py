import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_response_time_header_present(client: AsyncClient):
    response = await client.get("/health")
    assert "x-process-time" in response.headers


@pytest.mark.asyncio
async def test_middleware_does_not_break_response(client: AsyncClient):
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
