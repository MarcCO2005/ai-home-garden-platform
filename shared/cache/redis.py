import os
from typing import Optional, Any
import redis.asyncio as aioredis


class RedisClient:
    def __init__(self, url: Optional[str] = None) -> None:
        self._url = url or os.environ.get("REDIS_URL", "redis://localhost:6379/0")
        self._client: Optional[aioredis.Redis] = None

    async def connect(self) -> None:
        self._client = aioredis.from_url(self._url, decode_responses=True)

    async def disconnect(self) -> None:
        if self._client:
            await self._client.aclose()

    async def set(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        assert self._client, "Call connect() first"
        await self._client.set(key, value, ex=ttl)

    async def get(self, key: str) -> Optional[str]:
        assert self._client, "Call connect() first"
        return await self._client.get(key)

    async def delete(self, key: str) -> int:
        assert self._client, "Call connect() first"
        return await self._client.delete(key)

    async def publish(self, channel: str, message: str) -> None:
        assert self._client, "Call connect() first"
        await self._client.publish(channel, message)


_redis_client: Optional[RedisClient] = None


async def get_redis() -> RedisClient:
    """Application-scoped Redis singleton."""
    global _redis_client
    if _redis_client is None:
        _redis_client = RedisClient()
        await _redis_client.connect()
    return _redis_client
