from app.bots.base_bot import BaseBot


class ExpenseBot(BaseBot):

    name = "expense"

    async def handle(self, message: str):

        return f"Expense submitted: {message}"