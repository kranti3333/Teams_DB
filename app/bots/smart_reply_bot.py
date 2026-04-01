from app.bots.base_bot import BaseBot
from app.services.smart_reply_service import SmartReplyService


class SmartReplyBot(BaseBot):

    name = "smart_reply"

    async def handle(self, message: str):

        service = SmartReplyService()

        return await service.generate_replies(message)