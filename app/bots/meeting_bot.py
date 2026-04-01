from app.bots.base_bot import BaseBot
from app.services.meeting_ai_service import MeetingAIService


class MeetingBot(BaseBot):

    name = "meeting"

    async def handle(self, message: str):

        service = MeetingAIService()

        return await service.generate_meeting_notes(message)