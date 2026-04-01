from app.bots.base_bot import BaseBot


class ITSupportBot(BaseBot):

    name = "it_support"

    async def handle(self, message: str):

        return f"IT ticket created for issue: {message}"