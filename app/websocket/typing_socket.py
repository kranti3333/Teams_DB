from fastapi import WebSocket


async def typing(websocket: WebSocket, channel_id, user_id):

    await websocket.accept()

    await websocket.send_json({
        "channel_id": channel_id,
        "user_id": user_id,
        "status": "typing"
    })