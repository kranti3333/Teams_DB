from app.bots.base_bot import BaseBot


class SurveyBot(BaseBot):

    name = "survey"

    async def handle(self, message: str):

        return f"Survey response recorded: {message}"