from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update

from app.db.session import get_db
from app.core.dependencies import require_company_user, get_current_user
from app.core.meeting_permissions import (
    ensure_same_company,
    ensure_meeting_host,
    ensure_meeting_participant
)
from app.core.event_queue import publish_event, MEETING_STREAM

from app.models.meeting import Meeting
from app.models.meeting_participant import MeetingParticipant
from app.models.meeting_waiting_room import MeetingWaitingRoom
from app.models.message import Message

from app.schemas.meeting import MeetingCreate
from app.services.meeting_service import (
    create_meeting,
    get_meeting,
    join_meeting,
    leave_meeting
)
from app.websocket.meeting_ws import manager
from app.services.meeting_presence_service import add_active_participant, remove_active_participant
from app.services.livekit_service import generate_livekit_token
from app.core.config import settings

from app.bot_engine.bot_manager import BotManager
from app.schemas.meeting_ai_schema import MeetingSummaryRequest
from app.services.ai_service import generate_meeting_summary
from app.services.meeting_ai_service import MeetingAIService

router = APIRouter(
    prefix="/api/v1/meetings",
    tags=["Meetings"],
    dependencies=[Depends(get_current_user)]
)

bot_manager = BotManager()
service = MeetingAIService()


@router.post("")
async def create_new_meeting(
    payload: MeetingCreate,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_company_user)
):
    return await create_meeting(db, payload, user)

@router.get("/{meeting_id}")
async def get_meeting_details(
    meeting_id: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_company_user)
):

    meeting = await get_meeting(db, meeting_id, user.company_id)

    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found")

    return meeting


@router.post("/{meeting_id}/join")
async def join(
    meeting_id: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_company_user)
):

    meeting = await get_meeting(db, meeting_id, user.company_id)

    if not meeting:
        raise HTTPException(status_code=404)

    participant = await join_meeting(db, meeting_id, user)

    # add to active participants
    await add_active_participant(meeting_id, str(user.id))

    return participant

@router.post("/{meeting_id}/livekit-token")

async def livekit_token(
    meeting_id: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_company_user)
):

    await ensure_meeting_participant(meeting_id, user, db)

    token = generate_livekit_token(user.id, meeting_id)

    return {
        "token": token,
        "url": settings.LIVEKIT_URL
    }


@router.post("/{meeting_id}/leave")
async def leave(
    meeting_id: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_company_user)
):

    await ensure_meeting_participant(meeting_id, user, db)

    result = await leave_meeting(db, meeting_id, user)

    # remove from active participants
    await remove_active_participant(meeting_id, str(user.id))

    return result

@router.post("/{meeting_id}/chat")
async def meeting_chat(
    meeting_id: str,
    content: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_company_user)
):

    await ensure_meeting_participant(meeting_id, user, db)

    meeting = await get_meeting(db, meeting_id, user.company_id)

    if not meeting:
        raise HTTPException(404, "Meeting not found")

    message = Message(
        channel_id=meeting.channel_id,
        user_id=user.id,
        content=content
    )

    db.add(message)
    await db.commit()
    await db.refresh(message)


    return message

@router.post("/{meeting_id}/raise-hand")
async def raise_hand(
    meeting_id: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_company_user)
):

    await ensure_meeting_participant(meeting_id, user, db)

    await db.execute(
        update(MeetingParticipant)
        .where(
            MeetingParticipant.meeting_id == meeting_id,
            MeetingParticipant.user_id == user.id
        )
        .values(hand_raised=True)
    )

    await db.commit()

    await manager.emit(
        meeting_id,
        {
            "event": "raise_hand",
            "user_id": str(user.id)
        }
    )

    return {"status": "hand_raised"}


@router.post("/{meeting_id}/lower-hand")
async def lower_hand(
    meeting_id: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_company_user)
):

    await ensure_meeting_participant(meeting_id, user, db)

    await db.execute(
        update(MeetingParticipant)
        .where(
            MeetingParticipant.meeting_id == meeting_id,
            MeetingParticipant.user_id == user.id
        )
        .values(hand_raised=False)
    )

    await db.commit()

    return {"status": "hand_lowered"}


@router.post("/{meeting_id}/video-on")
async def video_on(
    meeting_id: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_company_user)
):

    await ensure_meeting_participant(meeting_id, user, db)

    await db.execute(
        update(MeetingParticipant)
        .where(
            MeetingParticipant.meeting_id == meeting_id,
            MeetingParticipant.user_id == user.id
        )
        .values(video_enabled=True)
    )

    await db.commit()

    return {"status": "video_enabled"}


@router.post("/{meeting_id}/video-off")
async def video_off(
    meeting_id: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_company_user)
):

    await ensure_meeting_participant(meeting_id, user, db)

    await db.execute(
        update(MeetingParticipant)
        .where(
            MeetingParticipant.meeting_id == meeting_id,
            MeetingParticipant.user_id == user.id
        )
        .values(video_enabled=False)
    )

    await db.commit()

    return {"status": "video_disabled"}


@router.post("/{meeting_id}/reaction")
async def meeting_reaction(
    meeting_id: str,
    emoji: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_company_user)
):

    await ensure_meeting_participant(meeting_id, user, db)

    await manager.emit(
        meeting_id,
        {
            "event": "reaction",
            "emoji": emoji,
            "user_id": str(user.id)
        }
    )

    return {"status": "reaction_sent"}

@router.post("/{meeting_id}/speaking")
async def speaking_event(
    meeting_id: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_company_user)
):

    await ensure_meeting_participant(meeting_id, user, db)

    await manager.broadcast(
        meeting_id,
        {
            "event": "speaking",
            "user_id": str(user.id)
        }
    )

    return {"status": "speaking"}

@router.post("/{meeting_id}/typing")
async def meeting_typing(
    meeting_id: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_company_user)
):

    await ensure_meeting_participant(meeting_id, user, db)

    await manager.broadcast(
        meeting_id,
        {
            "event": "typing",
            "user_id": str(user.id)
        }
    )

    return {"status": "typing"}

@router.post("/{meeting_id}/participants/{user_id}/mute")
async def mute_participant(
    meeting_id: str,
    user_id: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_company_user)
):

    await ensure_meeting_host(meeting_id, user, db)

    await db.execute(
        update(MeetingParticipant)
        .where(MeetingParticipant.meeting_id == meeting_id,
               MeetingParticipant.user_id == user_id)
        .values(is_muted=True)
    )

    await db.commit()

    return {"status": "muted"}

@router.post("/{meeting_id}/participants/{user_id}/unmute")
async def unmute_participant(
    meeting_id: str,
    user_id: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_company_user)
):

    await ensure_meeting_host(meeting_id, user, db)

    await db.execute(
        update(MeetingParticipant)
        .where(MeetingParticipant.meeting_id == meeting_id,
               MeetingParticipant.user_id == user_id)
        .values(is_muted=False)
    )

    await db.commit()

    return {"status": "unmuted"}


@router.post("/{meeting_id}/participants/{user_id}/mute")
async def mute_participant(
    meeting_id: str,
    user_id: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_company_user)
):

    await ensure_meeting_host(meeting_id, user, db)

    await db.execute(
        update(MeetingParticipant)
        .where(
            MeetingParticipant.meeting_id == meeting_id,
            MeetingParticipant.user_id == user_id
        )
        .values(is_muted=True)
    )

    await db.commit()

    return {"status": "user_muted_by_host"}

@router.delete("/{meeting_id}/participants/{user_id}")
async def remove_participant(
    meeting_id: str,
    user_id: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_company_user)
):

    await ensure_meeting_host(meeting_id, user, db)

    query = select(MeetingParticipant).where(
        MeetingParticipant.meeting_id == meeting_id,
        MeetingParticipant.user_id == user_id
    )

    result = await db.execute(query)

    participant = result.scalar_one_or_none()

    if not participant:
        raise HTTPException(404, "Participant not found")

    await db.delete(participant)
    await db.commit()

    return {"status": "removed"}

@router.post("/{meeting_id}/lock")
async def lock_meeting(
    meeting_id: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_company_user)
):

    await ensure_meeting_host(meeting_id, user, db)

    await db.execute(
        update(Meeting)
        .where(Meeting.id == meeting_id)
        .values(is_locked=True)
    )

    await db.commit()

    return {"status": "meeting_locked"}

@router.post("/{meeting_id}/record")
async def start_recording(
    meeting_id: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_company_user)
):

    await ensure_meeting_host(meeting_id, user, db)

    await db.execute(
        update(Meeting)
        .where(Meeting.id == meeting_id)
        .values(is_recording=True)
    )

    await db.commit()

    return {"status": "recording_started"}

@router.get("/{meeting_id}/recording")
async def get_recording(
    meeting_id: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_company_user)
):

    meeting = await ensure_same_company(meeting_id, user, db)

    return {"recording": meeting.is_recording}

@router.post("/{meeting_id}/view")
async def change_view(
    meeting_id: str,
    view_mode: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_company_user)
):
    """
    view_mode:
        gallery
        speaker
        large_gallery
        together
        focus
    """

    await ensure_meeting_participant(meeting_id, user, db)

    return {
        "event": "view_changed",
        "user_id": str(user.id),
        "view_mode": view_mode
    }

@router.post("/{meeting_id}/screen-share/start")
async def start_screen_share(
    meeting_id: str,
    share_type: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_company_user)
):
    """
    share_type:
        monitor (desktop)
        window
        browser (tab)
    """

    await ensure_meeting_participant(meeting_id, user, db)

    return {
        "event": "screen_share_started",
        "user_id": str(user.id),
        "meeting_id": meeting_id,
        "share_type": share_type
    }


@router.post("/{meeting_id}/screen-share/stop")
async def stop_screen_share(
    meeting_id: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_company_user)
):

    await ensure_meeting_participant(meeting_id, user, db)

    return {
        "event": "screen_share_stopped",
        "user_id": str(user.id),
        "meeting_id": meeting_id
    }

@router.post("/{meeting_id}/presenter-mode")
async def presenter_mode(
    meeting_id: str,
    mode: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_company_user)
):
    """
    Modes:
        overlay
        side_by_side
        content_only
    """

    await ensure_meeting_participant(meeting_id, user, db)

    return {
        "event": "presenter_mode",
        "mode": mode,
        "user_id": str(user.id)
    }


@router.get("/{meeting_id}/participants")
async def meeting_participants(
    meeting_id: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_company_user)
):

    await ensure_same_company(meeting_id, user, db)

    query = select(MeetingParticipant).where(
        MeetingParticipant.meeting_id == meeting_id
    )
    
    result = await db.execute(query)

    participants = result.scalars().all()

    return participants


@router.get("/{meeting_id}/active-participants")
async def active_participants(
    meeting_id: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_company_user)
):

    await ensure_same_company(meeting_id, user, db)

    from app.services.meeting_presence_service import get_active_participants

    participants = await get_active_participants(meeting_id)

    return {"active_participants": participants}

@router.post("/{meeting_id}/waiting-room/{user_id}/approve")
async def approve_waiting_user(
    meeting_id: str,
    user_id: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_company_user)
):

    await ensure_meeting_host(meeting_id, user, db)

    participant = MeetingParticipant(
        meeting_id=meeting_id,
        user_id=user_id
    )

    db.add(participant)

    await db.commit()

    return {"status": "approved"}

@router.get("/{meeting_id}/waiting-room")
async def waiting_room_list(
    meeting_id: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_company_user)
):

    await ensure_meeting_host(meeting_id, user, db)

    query = select(MeetingWaitingRoom).where(
        MeetingWaitingRoom.meeting_id == meeting_id
    )

    result = await db.execute(query)

    return result.scalars().all()


@router.get("/{meeting_id}/transcript")
async def transcript(
    meeting_id: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_company_user)
):

    await ensure_meeting_participant(meeting_id, user, db)

    return {
        "meeting_id": meeting_id,
        "transcript": []
    }
@router.post("/{meeting_id}/settings")
async def update_meeting_settings(
    meeting_id: str,
    settings: dict,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_company_user)
):
    """
    Update meeting configuration:
    audio_settings
    language
    video_effects
    """

    await ensure_meeting_host(meeting_id, user, db)

    await db.execute(
        update(Meeting)
        .where(Meeting.id == meeting_id)
        .values(**settings)
    )

    await db.commit()

    return {"status": "updated"}


# ====================================================
# AI MEETING FEATURES
# ====================================================

@router.post("/{meeting_id}/ai/summary")
async def meeting_summary(
    meeting_id: str,
    data: MeetingSummaryRequest,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_company_user)
):

    await ensure_meeting_participant(meeting_id, user, db)

    summary = await generate_meeting_summary(data.transcript)

    return {
        "meeting_id": meeting_id,
        "summary": summary
    }


@router.post("/{meeting_id}/ai/action-items")
async def meeting_action_items(
    meeting_id: str,
    transcript: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_company_user)
):

    await ensure_meeting_participant(meeting_id, user, db)

    result = await service.extract_action_items(transcript)

    return {
        "meeting_id": meeting_id,
        "action_items": result
    }


@router.post("/{meeting_id}/ai/questions")
async def meeting_questions(
    meeting_id: str,
    transcript: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_company_user)
):

    await ensure_meeting_participant(meeting_id, user, db)

    #result = await bot_manager.execute("meeting_questions", transcript)
    result = await service.extract_questions(transcript)

    return {
        "meeting_id": meeting_id,
        "questions": result
    }


@router.post("/{meeting_id}/ai/sentiment")
async def meeting_sentiment(
    meeting_id: str,
    transcript: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_company_user)
):

    await ensure_meeting_participant(meeting_id, user, db)

    #result = await bot_manager.execute("meeting_sentiment", transcript)
    result = await service.analyze_sentiment(transcript)
    
    return {
        "meeting_id": meeting_id,
        "sentiment": result
    }