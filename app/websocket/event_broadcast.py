from app.websocket.chat_socket import connections


async def broadcast_event(channel_id, event):

    if channel_id not in connections:
        return

    for ws in connections[channel_id]:
        await ws.send_json(event)