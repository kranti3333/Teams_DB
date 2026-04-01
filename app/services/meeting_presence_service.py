import redis.asyncio as redis
from app.core.config import settings

redis_client = redis.Redis(
    host=settings.REDIS_HOST,
    port=settings.REDIS_PORT,
    db=settings.REDIS_DB
)


async def add_active_participant(meeting_id: str, user_id: str):

    await redis_client.sadd(
        f"meeting:{meeting_id}:participants",
        user_id
    )


async def remove_active_participant(meeting_id: str, user_id: str):

    await redis_client.srem(
        f"meeting:{meeting_id}:participants",
        user_id
    )


async def get_active_participants(meeting_id: str):

    return await redis_client.smembers(
        f"meeting:{meeting_id}:participants"
    )