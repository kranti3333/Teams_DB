from app.core.redis import redis_client


class ReminderService:

    async def create_reminder(self, message: str, time: str):

        await redis_client.set(time, message)

        return {
            "status": "Reminder scheduled",
            "message": message,
            "time": time
        }