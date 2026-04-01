from sqlalchemy.ext.asyncio import AsyncSession
from app.models.leave_request import LeaveRequest


class LeaveService:

    async def create_leave(
        self,
        db: AsyncSession,
        user_id,
        start_date,
        end_date,
        reason
    ):

        leave = LeaveRequest(
            user_id=user_id,
            start_date=start_date,
            end_date=end_date,
            reason=reason
        )

        db.add(leave)

        await db.commit()

        await db.refresh(leave)

        return leave