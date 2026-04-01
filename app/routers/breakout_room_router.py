from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.core.dependencies import require_company_user
from app.core.meeting_permissions import ensure_meeting_host

from app.models.breakout_room import BreakoutRoom
from sqlalchemy import select, delete

from app.models.breakout_participant import BreakoutParticipant
from app.core.meeting_permissions import ensure_meeting_participant

router = APIRouter(prefix="/api/v1/breakout", tags=["Breakout Rooms"])


@router.post("/{meeting_id}")
async def create_breakout_room(
    meeting_id: str,
    name: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_company_user)
):

    await ensure_meeting_host(meeting_id, user, db)

    room = BreakoutRoom(
        meeting_id=meeting_id,
        name=name
    )

    db.add(room)

    await db.commit()

    return room

# -------------------------
# List
# -------------------------
@router.get("/{meeting_id}")
async def list_breakout_rooms(
    meeting_id: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_company_user)
):

    await ensure_meeting_participant(meeting_id, user, db)

    query = select(BreakoutRoom).where(
        BreakoutRoom.meeting_id == meeting_id
    )

    result = await db.execute(query)

    return result.scalars().all()

# ---------------------------
# Participants Join
# ---------------------------
@router.post("/{meeting_id}/join/{room_id}")
async def join_breakout_room(
    meeting_id: str,
    room_id: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_company_user)
):

    await ensure_meeting_participant(meeting_id, user, db)

    participant = BreakoutParticipant(
        room_id=room_id,
        user_id=user.id
    )

    db.add(participant)

    await db.commit()

    return {"status": "joined_breakout_room"}

# -------------------------------------------
# participant Leave
# -------------------------------------------
@router.post("/{room_id}/leave")
async def leave_breakout_room(
    room_id: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_company_user)
):

    query = select(BreakoutParticipant).where(
        BreakoutParticipant.room_id == room_id,
        BreakoutParticipant.user_id == user.id
    )

    result = await db.execute(query)

    participant = result.scalar_one_or_none()

    if participant:

        await db.delete(participant)

        await db.commit()

    return {"status": "left_breakout_room"}

# -----------------------------------------
# Move User Between Breakout Rooms (Host)
# -----------------------------------------
@router.post("/{meeting_id}/move/{user_id}/{room_id}")
async def move_participant(
    meeting_id: str,
    user_id: str,
    room_id: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_company_user)
):

    await ensure_meeting_host(meeting_id, user, db)

    query = select(BreakoutParticipant).where(
        BreakoutParticipant.user_id == user_id
    )

    result = await db.execute(query)

    participant = result.scalar_one_or_none()

    if participant:
        participant.room_id = room_id
    else:
        participant = BreakoutParticipant(
            room_id=room_id,
            user_id=user_id
        )
        db.add(participant)

    await db.commit()

    return {"status": "participant_moved"}

# ------------------------------------
# List Participants in Breakout Room
# ------------------------------------
@router.get("/participants/{room_id}")
async def breakout_participants(
    room_id: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_company_user)
):

    query = select(BreakoutParticipant).where(
        BreakoutParticipant.room_id == room_id
    )

    result = await db.execute(query)

    return result.scalars().all()

# ------------------------------
# Close breakout room
# ------------------------------

@router.delete("/{room_id}")
async def close_breakout_room(
    room_id: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_company_user)
):

    query = select(BreakoutRoom).where(
        BreakoutRoom.id == room_id
    )

    result = await db.execute(query)

    room = result.scalar_one_or_none()

    if not room:
        raise HTTPException(404, "Room not found")

    await ensure_meeting_host(room.meeting_id, user, db)

    await db.execute(
        delete(BreakoutParticipant)
        .where(BreakoutParticipant.room_id == room_id)
    )

    await db.delete(room)

    await db.commit()

    return {"status": "breakout_closed"}