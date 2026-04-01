from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db

from app.core.dependencies import require_roles

from app.services.read_service import (
    mark_message_read,
    bulk_mark_read,
    get_read_status,
    update_read_cursor,
    get_unread_count
)

router = APIRouter(prefix="/api/v1/messages", tags=["Read Receipts"])


# ----------------------------------------------------
# MARK MESSAGE READ
# ----------------------------------------------------
@router.post("/{message_id}/read")
async def mark_read(
    message_id: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_roles(["USER","TEAM_ADMIN","COMPANY_ADMIN"]))
):

    read = await mark_message_read(db, message_id, user)

    return {"message": "marked as read", "data": read}


# ----------------------------------------------------
# BULK READ
# ----------------------------------------------------
@router.post("/read/bulk")
async def bulk_read(
    messages: list[str],
    db: AsyncSession = Depends(get_db),
    user=Depends(require_roles(["USER","TEAM_ADMIN","COMPANY_ADMIN"]))
):

    reads = await bulk_mark_read(db, messages, user)

    return {"message": "bulk read completed", "count": len(reads)}


# ----------------------------------------------------
# READ STATUS
# ----------------------------------------------------
@router.get("/{message_id}/read-status")
async def read_status(
    message_id: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_roles(["USER","TEAM_ADMIN","COMPANY_ADMIN"]))
):

    reads = await get_read_status(db, message_id, user)

    return reads


# ----------------------------------------------------
# MARK CHANNEL READ
# ----------------------------------------------------
@router.post("/channels/{channel_id}/read")
async def mark_channel_read(
    channel_id: str,
    message_id: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_roles(["USER","TEAM_ADMIN","COMPANY_ADMIN"]))
):

    cursor = await update_read_cursor(
        db,
        user.id,
        channel_id,
        message_id
    )

    return {
        "message": "channel marked as read",
        "cursor": cursor
    }


# ----------------------------------------------------
# UNREAD COUNT
# ----------------------------------------------------
@router.get("/channels/{channel_id}/unread-count")
async def unread_count(
    channel_id: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_roles(["USER","TEAM_ADMIN","COMPANY_ADMIN"]))
):

    count = await get_unread_count(
        db,
        user,
        channel_id
    )

    return {
        "channel_id": channel_id,
        "unread_messages": count
    }