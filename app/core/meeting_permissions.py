from fastapi import HTTPException
from sqlalchemy import select

from app.models.meeting import Meeting
from app.models.meeting_participant import MeetingParticipant


async def ensure_same_company(meeting_id, user, db):

    query = select(Meeting).where(Meeting.id == meeting_id)

    result = await db.execute(query)

    meeting = result.scalar_one_or_none()

    if not meeting:
        raise HTTPException(404, "Meeting not found")

    if meeting.company_id != user.company_id:
        raise HTTPException(403, "Cross company access denied")

    return meeting


async def ensure_meeting_host(meeting_id, user, db):

    meeting = await ensure_same_company(meeting_id, user, db)

    if meeting.created_by != user.id and user.role not in ["COMPANY_ADMIN"]:
        raise HTTPException(403, "Host permission required")

    return meeting


async def ensure_meeting_participant(meeting_id, user, db):

    query = select(MeetingParticipant).where(
        MeetingParticipant.meeting_id == meeting_id,
        MeetingParticipant.user_id == user.id
    )

    result = await db.execute(query)

    participant = result.scalar_one_or_none()

    if not participant:
        raise HTTPException(403, "Not part of meeting")

    return participant