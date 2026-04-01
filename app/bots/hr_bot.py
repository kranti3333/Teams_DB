from app.bots.base_bot import BaseBot
from app.services.hr_service import HRService


class HRBot(BaseBot):

    name = "hr"

    async def handle(self, message: str):

        service = HRService()

        return await service.answer_hr_question(message)