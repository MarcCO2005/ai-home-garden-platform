import pytest
from unittest.mock import AsyncMock, patch
from shared.cache.redis import get_redis, RedisClient


@pytest.mark.asyncio
async def test_redis_set_and_get():
    with patch("shared.cache.redis.aioredis.from_url") as mock_from_url:
        mock_client = AsyncMock()
        mock_client.get.return_value = "test_value"
        mock_from_url.return_value = mock_client

        client = RedisClient(url="redis://localhost:6379/0")
        await client.connect()
        await client.set("test_key", "test_value", ttl=60)
        result = await client.get("test_key")
        assert result == "test_value"


@pytest.mark.asyncio
async def test_redis_delete():
    with patch("shared.cache.redis.aioredis.from_url") as mock_from_url:
        mock_client = AsyncMock()
        mock_client.delete.return_value = 1
        mock_from_url.return_value = mock_client

        client = RedisClient(url="redis://localhost:6379/0")
        await client.connect()
        deleted = await client.delete("test_key")
        assert deleted == 1
