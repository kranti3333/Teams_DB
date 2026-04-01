from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime

from app.models.meeting import Meeting
from app.models.meeting_participant import MeetingParticipant
from app.models.meeting_analytics import MeetingAnalytics


# ---------------------------------------------------
# CREATE MEETING
# ---------------------------------------------------
async def create_meeting(db: AsyncSession, payload, user):

    meeting = Meeting(
        title=payload.title,
        meeting_type=payload.meeting_type,
        created_by=user.id,
        company_id=user.company_id,
        channel_id=payload.channel_id,
        scheduled_at=payload.scheduled_at
    )

    db.add(meeting)

    await db.commit()
    await db.refresh(meeting)

    return meeting


# ---------------------------------------------------
# GET MEETING
# ---------------------------------------------------
async def get_meeting(db, meeting_id, company_id):

    query = select(Meeting).where(
        Meeting.id == meeting_id,
        Meeting.company_id == company_id
    )

    result = await db.execute(query)

    return result.scalar_one_or_none()


# ---------------------------------------------------
# JOIN MEETING
# ---------------------------------------------------
async def join_meeting(db, meeting_id, user):

    # check if user already joined
    existing = await db.execute(
        select(MeetingParticipant).where(
            MeetingParticipant.meeting_id == meeting_id,
            MeetingParticipant.user_id == user.id
        )
    )

    if existing.scalar_one_or_none():
        return existing.scalar_one()

    participant = MeetingParticipant(
        meeting_id=meeting_id,
        user_id=user.id
    )

    db.add(participant)

    # -------------------------
    # ANALYTICS UPDATE
    # -------------------------

    analytics_query = await db.execute(
        select(MeetingAnalytics).where(
            MeetingAnalytics.meeting_id == meeting_id
        )
    )

    analytics = analytics_query.scalar_one_or_none()

    if not analytics:

        analytics = MeetingAnalytics(
            meeting_id=meeting_id,
            total_participants=1,
            reactions_count=0,
            screen_share_seconds=0
        )

        db.add(analytics)

    else:
        analytics.total_participants += 1

    await db.commit()

    return participant


# ---------------------------------------------------
# LEAVE MEETING
# ---------------------------------------------------
async def leave_meeting(db, meeting_id, user):

    query = await db.execute(
        select(MeetingParticipant).where(
            MeetingParticipant.meeting_id == meeting_id,
            MeetingParticipant.user_id == user.id
        )
    )

    participant = query.scalar_one()

    participant.left_at = datetime.utcnow()

    # -------------------------
    # ANALYTICS UPDATE
    # -------------------------

    analytics_query = await db.execute(
        select(MeetingAnalytics).where(
            MeetingAnalytics.meeting_id == meeting_id
        )
    )

    analytics = analytics_query.scalar_one_or_none()

    if analytics and analytics.total_participants > 0:
        analytics.total_participants -= 1

    await db.commit()

    return participant