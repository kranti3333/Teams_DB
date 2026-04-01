from app.core.ai_client import generate_ai_response


class SentimentService:

    async def analyze_sentiment(self, text: str):

        prompt = f"""
        Analyze the sentiment of the following message.

        Message:
        {text}

        Return:
        Positive, Neutral, or Negative.
        """

        return await generate_ai_response(prompt)