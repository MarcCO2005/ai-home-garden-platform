import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_protected_route_without_key_returns_401(client: AsyncClient):
    response = await client.get("/health/secure")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_protected_route_with_wrong_key_returns_403(client: AsyncClient):
    response = await client.get("/health/secure", headers={"X-API-Key": "wrong"})
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_protected_route_with_valid_key_returns_200(client: AsyncClient):
    response = await client.get("/health/secure", headers={"X-API-Key": "dev-secret-key"})
    assert response.status_code == 200
    assert response.json()["authenticated"] is True
