from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.websocket.chat_socket import connect, disconnect, broadcast
from app.websocket.meeting_ws import manager

router = APIRouter()


@router.websocket("/ws/chat/{channel_id}")
async def websocket_chat(websocket: WebSocket, channel_id: str):

    await connect(channel_id, websocket, None)

    try:
        while True:

            data = await websocket.receive_json()

            await broadcast(channel_id, data)

    except Exception:
        await disconnect(channel_id, websocket)

@router.websocket("/ws/presence/{user_id}")
async def presence_ws(websocket: WebSocket, user_id: str):

    await connect(websocket, user_id)

    try:
        while True:
            await websocket.receive_text()

    except WebSocketDisconnect:
        await disconnect(user_id)

@router.websocket("/ws/{meeting_id}")
async def meeting_ws(websocket: WebSocket, meeting_id: str):

    await manager.connect(meeting_id, websocket)

    while True:

        data = await websocket.receive_json()

        await manager.broadcast(meeting_id, data)