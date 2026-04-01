from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.core.dependencies import require_roles

from app.services.presence_service import (
    update_presence,
    get_presence,
    set_custom_status
)

router = APIRouter(prefix="/api/v1/presence", tags=["Presence"])


# ----------------------------------------------------
# PRESENCE OPTIONS (for UI dropdown)
# ----------------------------------------------------
@router.get("/options")
async def presence_options():

    return {
        "statuses": [
            "online",
            "offline",
            "away",
            "busy",
            "do_not_disturb",
            "in_meeting",
            "on_call",
            "out_of_office"
        ],
        "default_custom_status": [
            {"emoji": "📅", "text": "In a meeting"},
            {"emoji": "🍽", "text": "Lunch"},
            {"emoji": "🏝", "text": "Vacation"},
            {"emoji": "💻", "text": "Working remotely"}
        ]
    }


# ----------------------------------------------------
# GET MY PRESENCE
# ----------------------------------------------------
@router.get("/me")
async def my_presence(
    db: AsyncSession = Depends(get_db),
    user=Depends(require_roles(["USER","TEAM_ADMIN","COMPANY_ADMIN"]))
):

    presence = await get_presence(db, user.id)

    if not presence:
        return {
            "user_id": user.id,
            "status": "offline"
        }

    return presence


# ----------------------------------------------------
# UPDATE STATUS
# ----------------------------------------------------
@router.post("/status")
async def update_status(
    status: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_roles(["USER","TEAM_ADMIN","COMPANY_ADMIN"]))
):

    presence = await update_presence(db, user.id, status)

    return {
        "user_id": user.id,
        "status": presence.status
    }


# ----------------------------------------------------
# CUSTOM STATUS
# ----------------------------------------------------
@router.post("/custom-status")
async def custom_status(
    text: str,
    emoji: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_roles(["USER","TEAM_ADMIN","COMPANY_ADMIN"]))
):

    presence = await set_custom_status(
        db,
        user.id,
        text,
        emoji
    )

    return {
        "user_id": user.id,
        "custom_status_text": presence.custom_status_text,
        "custom_status_emoji": presence.custom_status_emoji
    }


# ----------------------------------------------------
# GET OTHER USER PRESENCE
# ----------------------------------------------------
@router.get("/{user_id}")
async def get_user_presence(
    user_id: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_roles(["USER","TEAM_ADMIN","COMPANY_ADMIN"]))
):

    presence = await get_presence(db, user_id)

    if not presence:
        return {
            "user_id": user_id,
            "status": "offline"
        }

    return presence



