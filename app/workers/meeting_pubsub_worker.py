import json
from app.core.redis import redis_client
from app.websocket.meeting_ws import manager


async def start_meeting_pubsub_worker():

    pubsub = redis_client.pubsub()

    await pubsub.psubscribe("meeting:*")

    async for message in pubsub.listen():

        if message["type"] != "pmessage":
            continue

        channel = message["channel"].decode()

        meeting_id = channel.split(":")[1]

        payload = json.loads(message["data"])

        await manager.broadcast(meeting_id, payload)