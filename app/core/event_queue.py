import redis.asyncio as redis

redis_client = redis.Redis(host="localhost", port=6379)

MESSAGE_STREAM = "message_events"
MEETING_STREAM = "meeting_events"


async def publish_event(stream: str, data: dict):

    await redis_client.xadd(stream, data)