from app.bots.base_bot import BaseBot


class DocumentBot(BaseBot):

    name = "document"

    async def handle(self, message: str):

        return f"Document analysis result for: {message}"