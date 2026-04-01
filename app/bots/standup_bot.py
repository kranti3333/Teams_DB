from app.bots.base_bot import BaseBot


class StandupBot(BaseBot):

    name = "standup"

    async def handle(self, message: str):

        return f"Standup recorded: {message}"