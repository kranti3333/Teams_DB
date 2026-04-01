from fastapi import WebSocket

# user_id -> websocket
active_users = {}


async def connect(websocket: WebSocket, user_id: str):
    await websocket.accept()

    active_users[user_id] = websocket

    await broadcast_presence(user_id, "online")


async def disconnect(user_id: str):

    if user_id in active_users:
        del active_users[user_id]

    await broadcast_presence(user_id, "offline")


async def broadcast_presence(user_id: str, status: str):

    data = {
        "event": "presence_update",
        "user_id": user_id,
        "status": status
    }

    for ws in active_users.values():
        await ws.send_json(data)