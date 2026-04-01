from app.core.ai_client import generate_ai_response


class SummaryService:

    async def summarize_chat(self, text: str):

        prompt = f"""
        Summarize the following conversation.

        Conversation:
        {text}

        Provide a short summary.
        """

        return await generate_ai_response(prompt)