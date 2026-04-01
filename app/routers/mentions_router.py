from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.core.dependencies import require_roles

from app.services.mention_service import (
    get_mentions,
    get_unread_mentions,
    mark_mention_read,
    mark_all_mentions_read
)

router = APIRouter(prefix="/api/v1/mentions", tags=["Mentions"])


# ----------------------------------------------------
# LIST MENTIONS
# ----------------------------------------------------
@router.get("")
async def list_mentions(
    db: AsyncSession = Depends(get_db),
    user=Depends(require_roles(["USER","TEAM_ADMIN","COMPANY_ADMIN"]))
):

    mentions = await get_mentions(db, user)

    return mentions


# ----------------------------------------------------
# UNREAD MENTIONS
# ----------------------------------------------------
@router.get("/unread")
async def unread_mentions(
    db: AsyncSession = Depends(get_db),
    user=Depends(require_roles(["USER","TEAM_ADMIN","COMPANY_ADMIN"]))
):

    mentions = await get_unread_mentions(db, user)

    return mentions


# ----------------------------------------------------
# MARK READ
# ----------------------------------------------------
@router.post("/{mention_id}/mark-read")
async def mark_read(
    mention_id: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_roles(["USER","TEAM_ADMIN","COMPANY_ADMIN"]))
):

    mention = await mark_mention_read(db, mention_id, user)

    return {"message": "mention marked as read", "mention": mention}


# ----------------------------------------------------
# MARK ALL READ
# ----------------------------------------------------
@router.post("/mark-all-read")
async def mark_all_read(
    db: AsyncSession = Depends(get_db),
    user=Depends(require_roles(["USER","TEAM_ADMIN","COMPANY_ADMIN"]))
):

    await mark_all_mentions_read(db, user)

    return {"message": "all mentions marked read"}