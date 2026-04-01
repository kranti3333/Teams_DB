from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.core.dependencies import require_roles
#from app.core.security import get_current_user

from app.schemas.channel_schema import ChannelCreate, ChannelUpdate

from app.services.channel_service import (
    create_channel,
    list_channels,
    get_channel,
    get_channel_by_slug,
    update_channel,
    archive_channel,
    unarchive_channel
)

router = APIRouter(prefix="/api/v1/channels", tags=["Channels"])


# CREATE CHANNEL
@router.post("")
async def create_channel_endpoint(
    data: ChannelCreate,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_roles(["TEAM_ADMIN","COMPANY_ADMIN"]))
):

    channel = await create_channel(db, data, user)

    return channel


# LIST CHANNELS
@router.get("")
async def list_channels_endpoint(
    db: AsyncSession = Depends(get_db),
    user=Depends(require_roles(["USER","TEAM_ADMIN","COMPANY_ADMIN"]))
):

    return await list_channels(db, user)


# GET CHANNEL
@router.get("/{channel_id}")
async def get_channel_endpoint(
    channel_id: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_roles(["USER","TEAM_ADMIN","COMPANY_ADMIN"]))
):

    channel = await get_channel(db, channel_id, user.company_id)

    if not channel:
        raise HTTPException(404, "Channel not found")
    
    if channel.company_id != user.company_id:
        raise HTTPException(403, "Forbidden")

    return channel


# GET CHANNEL BY SLUG
@router.get("/slug/{slug}")
async def get_channel_slug_endpoint(
    slug: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_roles(["USER","TEAM_ADMIN","COMPANY_ADMIN"])),
    #current_user = Depends(get_current_user)
):

    channel = await get_channel_by_slug(db, slug, user)

    if not channel:
        raise HTTPException(404, "Channel not found")
    
    if channel.company_id != user.company_id:
        raise HTTPException(403, "Forbidden")

    return channel


# UPDATE CHANNEL
@router.put("/{channel_id}")
async def update_channel_endpoint(
    channel_id: str,
    data: ChannelUpdate,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_roles(["TEAM_ADMIN","COMPANY_ADMIN"]))
):

    channel = await get_channel(db, channel_id)

    if not channel:
        raise HTTPException(404, "Channel not found")
    
    if channel.company_id != user.company_id:
        raise HTTPException(403, "Forbidden")

    return await update_channel(db, channel, data)


# ARCHIVE CHANNEL
@router.post("/{channel_id}/archive")
async def archive_channel_endpoint(
    channel_id: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_roles(["TEAM_ADMIN","COMPANY_ADMIN"]))
):

    channel = await get_channel(db, channel_id)

    if not channel:
        raise HTTPException(404, "Channel not found")

    if channel.company_id != user.company_id:
        raise HTTPException(403, "Forbidden")
    
    return await archive_channel(db, channel)


# UNARCHIVE CHANNEL
@router.post("/{channel_id}/unarchive")
async def unarchive_channel_endpoint(
    channel_id: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_roles(["TEAM_ADMIN","COMPANY_ADMIN"]))
):

    channel = await get_channel(db, channel_id)

    if not channel:
        raise HTTPException(404, "Channel not found")

    if channel.company_id != user.company_id:
        raise HTTPException(403, "Forbidden")

    return await unarchive_channel(db, channel)


# DELETE CHANNEL
@router.delete("/{channel_id}")
async def delete_channel_endpoint(
    channel_id: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_roles(["COMPANY_ADMIN"]))
):

    channel = await get_channel(db, channel_id)

    if not channel:
        raise HTTPException(404, "Channel not found")

    if channel.company_id != user.company_id:
        raise HTTPException(403, "Forbidden")

    await db.delete(channel)
    await db.commit()

    return {"message": "channel deleted"}