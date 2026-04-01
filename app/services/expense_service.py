from sqlalchemy.ext.asyncio import AsyncSession
from app.models.expense import Expense


class ExpenseService:

    async def submit_expense(
        self,
        db: AsyncSession,
        user_id,
        amount,
        description
    ):

        expense = Expense(
            user_id=user_id,
            amount=amount,
            description=description
        )

        db.add(expense)

        await db.commit()

        await db.refresh(expense)

        return expense