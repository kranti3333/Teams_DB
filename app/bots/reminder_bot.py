from app.bots.base_bot import BaseBot
from app.services.reminder_service import ReminderService


class ReminderBot(BaseBot):

    name = "reminder"

    async def handle(self, message: str):

        service = ReminderService()

        return await service.create_reminder(message, "scheduled_time")