from app.bots.base_bot import BaseBot
from app.services.translation_service import TranslationService


class TranslationBot(BaseBot):

    name = "translation"

    async def handle(self, message: dict):

        service = TranslationService()

        text = message["text"]
        language = message["language"]

        return await service.translate(text, language)