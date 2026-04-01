from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.db.session import get_db

from app.core.dependencies import require_company_user, get_current_user
from app.core.meeting_permissions import (
    ensure_meeting_participant,
    ensure_meeting_host,
    ensure_same_company
)

from app.schemas.meeting_ai_schema import TranscriptChunk
from app.services.meeting_ai_service import (
    generate_live_notes,
    extract_meeting_tasks
)

from app.models.meeting_transcript import MeetingTranscript
from app.models.meeting_task import MeetingTask


router = APIRouter(
    prefix="/api/v1/meetings",
    tags=["Meeting AI"],
    dependencies=[Depends(get_current_user)]
)


# ---------------------------------------------------
# Add transcript chunk (only participants)
# ---------------------------------------------------

@router.post("/{meeting_id}/transcript")

async def add_transcript(
    meeting_id: str,
    data: TranscriptChunk,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_company_user)
):

    await ensure_meeting_participant(meeting_id, user, db)

    transcript = MeetingTranscript(
        meeting_id=meeting_id,
        speaker_id=data.speaker_id,
        text=data.text
    )

    db.add(transcript)
    await db.commit()

    return {"status": "transcript_added"}


# ---------------------------------------------------
# Generate Live Notes (participants)
# ---------------------------------------------------

@router.post("/{meeting_id}/ai/live-notes")

async def live_notes(
    meeting_id: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_company_user)
):

    await ensure_meeting_participant(meeting_id, user, db)

    notes = await generate_live_notes(db, meeting_id)

    return {
        "meeting_id": meeting_id,
        "notes": notes
    }


# ---------------------------------------------------
# Extract AI Tasks (only host)
# ---------------------------------------------------

@router.post("/{meeting_id}/ai/extract-tasks")

async def extract_tasks(
    meeting_id: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_company_user)
):

    await ensure_meeting_host(meeting_id, user, db)

    tasks = await extract_meeting_tasks(db, meeting_id)

    return {
        "meeting_id": meeting_id,
        "tasks": tasks
    }


# ---------------------------------------------------
# List meeting tasks (participants)
# ---------------------------------------------------

@router.get("/{meeting_id}/tasks")

async def list_tasks(
    meeting_id: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_company_user)
):

    await ensure_meeting_participant(meeting_id, user, db)

    result = await db.execute(
        select(MeetingTask).where(
            MeetingTask.meeting_id == meeting_id
        )
    )

    tasks = result.scalars().all()

    return tasks