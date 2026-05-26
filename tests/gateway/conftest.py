import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from services.gateway.main import create_app


@pytest_asyncio.fixture
async def client() -> AsyncClient:
    app = create_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        yield ac
