import redis.asyncio as redis
from app.websocket.meeting_ws import manager

redis_client = redis.Redis(host="localhost", port=6379)


async def start_meeting_worker():

    last_id = "0-0"

    while True:

        events = await redis_client.xread(
            {"meeting_events": last_id},
            block=0
        )

        for stream, messages in events:

            for message_id, data in messages:

                meeting_id = data[b"meeting_id"].decode()

                payload = {
                    "event": data[b"event"].decode()
                }

                if b"user_id" in data:
                    payload["user_id"] = data[b"user_id"].decode()

                if b"emoji" in data:
                    payload["emoji"] = data[b"emoji"].decode()

                await manager.broadcast(meeting_id, payload)

                last_id = message_id