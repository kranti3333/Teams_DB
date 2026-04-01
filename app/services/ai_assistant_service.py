from app.core.ai_client import generate_ai_response


class AIAssistantService:

    async def chat(self, message: str):

        response = await generate_ai_response(message)

        return response