from app.core.ai_client import generate_ai_response


class TranslationService:

    async def translate(self, text: str, language: str):

        prompt = f"""
        Translate the following text into {language}.

        Text:
        {text}
        """

        return await generate_ai_response(prompt)