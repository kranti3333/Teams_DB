from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import update

from app.models.meeting_participant import MeetingParticipant


class ParticipantService:

    @staticmethod
    async def mute_user(db: AsyncSession, meeting_id, user_id):

        await db.execute(
            update(MeetingParticipant)
            .where(MeetingParticipant.meeting_id == meeting_id)
            .where(MeetingParticipant.user_id == user_id)
            .values(is_muted=True)
        )

        await db.commit()

        return {"status": "muted"}


    @staticmethod
    async def unmute_user(db: AsyncSession, meeting_id, user_id):

        await db.execute(
            update(MeetingParticipant)
            .where(MeetingParticipant.meeting_id == meeting_id)
            .where(MeetingParticipant.user_id == user_id)
            .values(is_muted=False)
        )

        await db.commit()

        return {"status": "unmuted"}


    @staticmethod
    async def toggle_camera(db: AsyncSession, meeting_id, user_id):

        await db.execute(
            update(MeetingParticipant)
            .where(MeetingParticipant.meeting_id == meeting_id)
            .where(MeetingParticipant.user_id == user_id)
            .values(is_video_off=False)
        )

        await db.commit()

        return {"status": "camera_on"}