import uuid
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
import redis.asyncio as aioredis
from services.gateway.config import get_settings
from shared.logging.structured import get_logger

router = APIRouter(tags=["websocket"])
logger = get_logger(__name__)


async def get_redis_client() -> aioredis.Redis:
    settings = get_settings()
    return aioredis.from_url(settings.redis_url, decode_responses=True)


@router.websocket("/ws/logs/{workflow_id}")
async def stream_agent_logs(websocket: WebSocket, workflow_id: uuid.UUID):
    await websocket.accept()
    redis = await get_redis_client()
    channel = f"agent_logs:{workflow_id}"
    pubsub = redis.pubsub()
    await pubsub.subscribe(channel)
    logger.info("ws.connected", workflow_id=str(workflow_id), channel=channel)
    try:
        async for message in pubsub.listen():
            if message["type"] == "message":
                await websocket.send_text(message["data"])
    except WebSocketDisconnect:
        logger.info("ws.disconnected", workflow_id=str(workflow_id))
    finally:
        await pubsub.unsubscribe(channel)
        await pubsub.aclose()
        await redis.aclose()
