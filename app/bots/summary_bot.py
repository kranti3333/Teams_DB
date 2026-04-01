from app.bots.base_bot import BaseBot
from app.services.summary_service import SummaryService


class SummaryBot(BaseBot):

    name = "summary"

    async def handle(self, message: str):

        service = SummaryService()

        return await service.summarize_chat(message)