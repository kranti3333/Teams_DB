from app.core.ai_client import generate_ai_response


class SmartReplyService:

    async def generate_replies(self, message: str):

        prompt = f"""
        Generate 3 short reply suggestions for the message.

        Message:
        {message}

        Return concise replies.
        """

        response = await generate_ai_response(prompt)

        return response