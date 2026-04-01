from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete

from app.db.session import get_db

from app.core.dependencies import require_company_user
from app.core.meeting_permissions import (
    ensure_same_company,
    ensure_meeting_host,
    ensure_meeting_participant
)

from app.models.meeting_poll import MeetingPoll
from app.models.meeting_poll_option import MeetingPollOption
from app.models.meeting import Meeting

router = APIRouter(prefix="/api/v1/meeting-polls", tags=["Meeting Polls"])


# ---------------------------------------------------------
# CREATE POLL (HOST / ADMIN ONLY)
# ---------------------------------------------------------
@router.post("/{meeting_id}")
async def create_poll(
    meeting_id: str,
    question: str,
    options: list[str],
    db: AsyncSession = Depends(get_db),
    user=Depends(require_company_user)
):

    # Multi-tenant check
    await ensure_same_company(meeting_id, user, db)

    # RBAC → only meeting host or admin
    await ensure_meeting_host(meeting_id, user, db)

    poll = MeetingPoll(
        meeting_id=meeting_id,
        question=question
    )

    db.add(poll)
    await db.commit()
    await db.refresh(poll)

    for option in options:

        opt = MeetingPollOption(
            poll_id=poll.id,
            option_text=option
        )

        db.add(opt)

    await db.commit()

    return {
        "poll_id": poll.id,
        "question": question,
        "options": options
    }


# ---------------------------------------------------------
# LIST POLLS FOR MEETING
# ---------------------------------------------------------
@router.get("/{meeting_id}")
async def list_meeting_polls(
    meeting_id: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_company_user)
):

    # must be participant
    await ensure_meeting_participant(meeting_id, user, db)

    query = select(MeetingPoll).where(
        MeetingPoll.meeting_id == meeting_id
    )

    result = await db.execute(query)

    polls = result.scalars().all()

    return polls


# ---------------------------------------------------------
# GET POLL OPTIONS
# ---------------------------------------------------------
@router.get("/options/{poll_id}")
async def get_poll_options(
    poll_id: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_company_user)
):

    query = select(MeetingPoll).where(MeetingPoll.id == poll_id)

    result = await db.execute(query)

    poll = result.scalar_one_or_none()

    if not poll:
        raise HTTPException(404, "Poll not found")

    # tenant protection
    await ensure_meeting_participant(poll.meeting_id, user, db)

    options_query = select(MeetingPollOption).where(
        MeetingPollOption.poll_id == poll_id
    )

    options_result = await db.execute(options_query)

    options = options_result.scalars().all()

    return options


# ---------------------------------------------------------
# VOTE IN POLL
# ---------------------------------------------------------
@router.post("/{poll_id}/vote/{option_id}")
async def vote_poll(
    poll_id: str,
    option_id: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_company_user)
):

    poll_query = select(MeetingPoll).where(MeetingPoll.id == poll_id)

    poll_result = await db.execute(poll_query)

    poll = poll_result.scalar_one_or_none()

    if not poll:
        raise HTTPException(404, "Poll not found")

    # must belong to meeting
    await ensure_meeting_participant(poll.meeting_id, user, db)

    option_query = select(MeetingPollOption).where(
        MeetingPollOption.id == option_id
    )

    option_result = await db.execute(option_query)

    option = option_result.scalar_one_or_none()

    if not option:
        raise HTTPException(404, "Option not found")

    option.votes += 1

    await db.commit()

    return {"status": "vote_recorded", "votes": option.votes}

# --------------------------------
# Delete post 
# --------------------------------
@router.delete("/{poll_id}")
async def delete_poll(
    poll_id: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_company_user)
):

    query = select(MeetingPoll).where(MeetingPoll.id == poll_id)

    result = await db.execute(query)

    poll = result.scalar_one_or_none()

    if not poll:
        raise HTTPException(404, "Poll not found")

    await ensure_meeting_host(poll.meeting_id, user, db)

    await db.execute(
        delete(MeetingPollOption)
        .where(MeetingPollOption.poll_id == poll_id)
    )

    await db.delete(poll)

    await db.commit()

    return {"status": "poll_deleted"}

# --------------------------------
# Close_Poll
# --------------------------------
@router.post("/{poll_id}/close")
async def close_poll(
    poll_id: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_company_user)
):

    query = select(MeetingPoll).where(MeetingPoll.id == poll_id)

    result = await db.execute(query)

    poll = result.scalar_one_or_none()

    if not poll:
        raise HTTPException(404, "Poll not found")

    await ensure_meeting_host(poll.meeting_id, user, db)

    poll.is_closed = True

    await db.commit()

    return {"status": "poll_closed"}

# --------------------------------
# Poll Result
# --------------------------------
@router.get("/{poll_id}/results")
async def poll_results(
    poll_id: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_company_user)
):

    query = select(MeetingPoll).where(MeetingPoll.id == poll_id)

    result = await db.execute(query)

    poll = result.scalar_one_or_none()

    if not poll:
        raise HTTPException(404, "Poll not found")

    await ensure_meeting_participant(poll.meeting_id, user, db)

    options_query = select(MeetingPollOption).where(
        MeetingPollOption.poll_id == poll_id
    )

    options_result = await db.execute(options_query)

    options = options_result.scalars().all()

    return options