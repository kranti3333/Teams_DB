from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.message import Message
from app.models.channel import Channel
from app.models.channel_member import ChannelMember


# ----------------------------------------------------
# SEARCH MESSAGES
# ----------------------------------------------------
async def search_messages(db: AsyncSession, query, user, limit, offset):

    member_channels = await db.execute(
        select(ChannelMember.channel_id)
        .where(ChannelMember.user_id == user.id)
    )

    channel_ids = [c[0] for c in member_channels.all()]

    result = await db.execute(
        select(Message)
        .where(Message.channel_id.in_(channel_ids))
        .where(Message.content.ilike(f"%{query}%"))
        .limit(limit)
        .offset(offset)
    )

    return result.scalars().all()


# ----------------------------------------------------
# SEARCH CHANNELS
# ----------------------------------------------------
async def search_channels(db: AsyncSession, query, user, limit, offset):

    result = await db.execute(
        select(Channel)
        .where(Channel.company_id == user.company_id)
        .where(Channel.name.ilike(f"%{query}%"))
        .limit(limit)
        .offset(offset)
    )

    return result.scalars().all()