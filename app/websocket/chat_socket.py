from fastapi import WebSocket
from app.core.redis import redis_client

connections = {}


async def connect(channel_id: str, websocket: WebSocket):

    await websocket.accept()

    if channel_id not in connections:
        connections[channel_id] = []

    connections[channel_id].append(websocket)


async def disconnect(channel_id: str, websocket: WebSocket):

    connections[channel_id].remove(websocket)


async def broadcast(channel_id: str, message: dict):

    # publish to redis
    await redis_client.publish(channel_id, str(message))

    # local broadcast
    for ws in connections.get(channel_id, []):
        await ws.send_json(message)