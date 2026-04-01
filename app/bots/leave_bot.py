from app.bots.base_bot import BaseBot


class LeaveBot(BaseBot):

    name = "leave"

    async def handle(self, message: str):

        return f"Leave request processed: {message}"