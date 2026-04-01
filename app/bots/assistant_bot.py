
from app.bots.base_bot import BaseBot
from openai import AsyncOpenAI
from app.core.config import settings


client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)

print("OPENAI KEY:", settings.OPENAI_API_KEY)

class AssistantBot(BaseBot):

    name = "assistant"

    async def handle(self, message: str):

        response = await client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "You are a helpful workspace assistant."},
                {"role": "user", "content": message}
            ]
        )

        return response.choices[0].message.content