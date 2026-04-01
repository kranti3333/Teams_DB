import redis.asyncio as redis
from app.websocket.event_broadcast import broadcast_event

redis_client = redis.Redis(host="localhost", port=6379)


async def start_message_worker():

    last_id = "0-0"

    while True:

        events = await redis_client.xread(
            {"message_events": last_id},
            block=0
        )

        for stream, messages in events:

            for message_id, data in messages:

                channel_id = data[b"channel_id"].decode()

                await broadcast_event(
                    channel_id,
                    {
                        "event": data[b"event"].decode(),
                        "message_id": data[b"message_id"].decode()
                    }
                )

                last_id = message_id