from app.core.redis import redis_client
from app.websocket.chat_socket import connections


async def redis_subscriber():

    pubsub = redis_client.pubsub()

    await pubsub.psubscribe("*")

    async for message in pubsub.listen():

        if message["type"] != "pmessage":
            continue

        channel = message["channel"]

        for ws in connections.get(channel, []):
            await ws.send_text(message["data"])