from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.channel import Channel
from app.models.channel_member import ChannelMember


# ----------------------------------------------------
# VALIDATE CHANNEL ACCESS
# ----------------------------------------------------
async def validate_channel_access(db: AsyncSession, channel_id, user):

    result = await db.execute(
        select(Channel).where(Channel.id == channel_id)
    )

    channel = result.scalar_one_or_none()

    if not channel:
        raise Exception("Channel not found")

    # Multi-tenant validation
    if channel.company_id != user.company_id:
        raise Exception("Cross company access denied")

    # Channel membership
    member = await db.execute(
        select(ChannelMember)
        .where(ChannelMember.channel_id == channel_id)
        .where(ChannelMember.user_id == user.id)
    )

    if not member.scalar_one_or_none():
        raise Exception("User not part of this channel")

    return channel


# ----------------------------------------------------
# START TYPING
# ----------------------------------------------------
async def start_typing(db: AsyncSession, channel_id, user):

    await validate_channel_access(db, channel_id, user)

    return {
        "channel_id": channel_id,
        "user_id": str(user.id),
        "status": "typing"
    }


# ----------------------------------------------------
# STOP TYPING
# ----------------------------------------------------
async def stop_typing(db: AsyncSession, channel_id, user):

    await validate_channel_access(db, channel_id, user)

    return {
        "channel_id": channel_id,
        "user_id": str(user.id),
        "status": "stopped"
    }