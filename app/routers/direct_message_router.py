from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.db.session import get_db

from app.models.user import User
from app.models.channel import Channel
from app.models.channel_member import ChannelMember
from app.models.message import Message

from app.schemas.direct_message_schema import DirectMessageCreate

from app.core.dependencies import require_roles

from app.services.direct_message_service import (
    get_or_create_dm_channel,
    send_dm_message
)
from app.services.ai_service import assistant_chat, smart_reply
from app.schemas.ai_schema import AIMessageRequest

router = APIRouter(prefix="/api/v1/dm", tags=["Direct Messages"])


# ----------------------------------------------------
# SEND DIRECT MESSAGE
# ----------------------------------------------------
@router.post("/{target_user_id}")
async def send_direct_message(
    target_user_id: str,
    data: DirectMessageCreate,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_roles(["USER","TEAM_ADMIN","COMPANY_ADMIN"]))
):

    result = await db.execute(select(User).where(User.id == target_user_id))
    target_user = result.scalar_one_or_none()

    if not target_user:
        raise HTTPException(404, "User not found")

    if target_user.company_id != user.company_id:
        raise HTTPException(403, "Cross company messaging not allowed")

    channel = await get_or_create_dm_channel(
        db,
        user.id,
        target_user_id,
        user.company_id
    )

    msg = await send_dm_message(
        db,
        channel.id,
        user.id,
        data
    )

    return msg


# ----------------------------------------------------
# GET DM CHANNELS (User Conversations)
# ----------------------------------------------------
@router.get("")
async def get_my_dm_channels(
    db: AsyncSession = Depends(get_db),
    user=Depends(require_roles(["USER","TEAM_ADMIN","COMPANY_ADMIN"]))
):

    result = await db.execute(
        select(Channel)
        .join(ChannelMember)
        .where(ChannelMember.user_id == user.id)
        .where(Channel.type == "direct")
    )

    return result.scalars().all()


# ----------------------------------------------------
# GET MESSAGES IN DM CHANNEL
# ----------------------------------------------------
@router.get("/{channel_id}/messages")
async def get_dm_messages(
    channel_id: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_roles(["USER","TEAM_ADMIN","COMPANY_ADMIN"]))
):

    # check membership
    member = await db.execute(
        select(ChannelMember)
        .where(ChannelMember.channel_id == channel_id)
        .where(ChannelMember.user_id == user.id)
    )

    if not member.scalar_one_or_none():
        raise HTTPException(403, "Not a member of this DM")

    result = await db.execute(
        select(Message)
        .where(Message.channel_id == channel_id)
        .order_by(Message.created_at)
    )

    return result.scalars().all()

# =====================================================
# AI DIRECT MESSAGE ASSISTANT
# =====================================================

@router.post("/{channel_id}/ai/assistant")
async def dm_ai_assistant(
    channel_id: str,
    data: AIMessageRequest,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_roles(["USER","TEAM_ADMIN","COMPANY_ADMIN"]))
):

    # verify membership
    member = await db.execute(
        select(ChannelMember)
        .where(ChannelMember.channel_id == channel_id)
        .where(ChannelMember.user_id == user.id)
    )

    if not member.scalar_one_or_none():
        raise HTTPException(403, "Not a member")

    response = await assistant_chat(data.message)

    bot_msg = Message(
        channel_id=channel_id,
        user_id=user.id,
        content=response,
        is_bot_message=True
    )

    db.add(bot_msg)
    await db.commit()
    await db.refresh(bot_msg)

    return bot_msg