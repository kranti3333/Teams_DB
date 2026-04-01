from app.bots.base_bot import BaseBot
from app.services.sentiment_service import SentimentService


class SentimentBot(BaseBot):

    name = "sentiment"

    async def handle(self, message: str):

        service = SentimentService()

        return await service.analyze_sentiment(message)