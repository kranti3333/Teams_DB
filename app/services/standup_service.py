from sqlalchemy.ext.asyncio import AsyncSession
from app.models.standup import Standup
from datetime import date


class StandupService:

    async def submit_standup(
        self,
        db: AsyncSession,
        user_id,
        yesterday,
        today,
        blockers
    ):

        report = Standup(
            user_id=user_id,
            yesterday=yesterday,
            today=today,
            blockers=blockers,
            date=date.today()
        )

        db.add(report)

        await db.commit()

        await db.refresh(report)

        return report