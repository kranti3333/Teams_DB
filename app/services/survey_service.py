from sqlalchemy.ext.asyncio import AsyncSession
from app.models.survey import Survey


class SurveyService:

    async def save_response(
        self,
        db: AsyncSession,
        user_id,
        question,
        answer
    ):

        survey = Survey(
            user_id=user_id,
            question=question,
            answer=answer
        )

        db.add(survey)

        await db.commit()

        await db.refresh(survey)

        return survey