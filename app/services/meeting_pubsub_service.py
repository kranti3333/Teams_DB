import json
from app.core.redis import redis_client


async def publish_meeting_event(meeting_id: str, payload: dict):

    await redis_client.publish(
        f"meeting:{meeting_id}",
        json.dumps(payload)
    )