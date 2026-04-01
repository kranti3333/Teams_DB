import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.channel import Channel
from app.models.channel_member import ChannelMember
from app.models.message import Message
from app.models.user import User


async def get_or_create_dm_channel(db: AsyncSession, user_id, target_user_id, company_id):

    # find existing DM channel where both users are members
    result = await db.execute(
        select(Channel)
        .join(ChannelMember)
        .where(Channel.type == "direct")
        .where(Channel.company_id == company_id)
    )

    channels = result.scalars().all()

    for ch in channels:

        members = await db.execute(
            select(ChannelMember.user_id).where(ChannelMember.channel_id == ch.id)
        )

        member_ids = [m[0] for m in members.all()]

        if user_id in member_ids and target_user_id in member_ids:
            return ch

    # create new DM channel
    channel = Channel(
        name="direct",
        slug=str(uuid.uuid4()),
        type="direct",
        company_id=company_id,
        created_by=user_id
    )

    db.add(channel)
    await db.commit()
    await db.refresh(channel)

    db.add(ChannelMember(channel_id=channel.id, user_id=user_id))
    db.add(ChannelMember(channel_id=channel.id, user_id=target_user_id))

    await db.commit()

    return channel


async def send_dm_message(db: AsyncSession, channel_id, sender_id, data):

    msg = Message(
        channel_id=channel_id,
        user_id=sender_id,
        content=data.content,
        content_type=data.content_type
    )

    db.add(msg)
    await db.commit()
    await db.refresh(msg)

    return msg