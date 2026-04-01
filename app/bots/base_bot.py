class BaseBot:

    name = "base"

    async def handle(self, message):
        raise NotImplementedError("Bot must implement handle()")