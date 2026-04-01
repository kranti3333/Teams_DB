
from fastapi import WebSocket
from app.services.meeting_pubsub_service import publish_meeting_event


class MeetingManager:

    def __init__(self):
        self.rooms = {}

    async def connect(self, meeting_id: str, websocket: WebSocket):

        await websocket.accept()

        if meeting_id not in self.rooms:
            self.rooms[meeting_id] = []

        self.rooms[meeting_id].append(websocket)

    async def disconnect(self, meeting_id: str, websocket: WebSocket):

        if meeting_id in self.rooms:
            self.rooms[meeting_id].remove(websocket)

    async def broadcast(self, meeting_id: str, message: dict):

        for ws in self.rooms.get(meeting_id, []):
            await ws.send_json(message)

    async def emit(self, meeting_id: str, payload: dict):

        await publish_meeting_event(meeting_id, payload)


manager = MeetingManager()