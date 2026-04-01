from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.models.message_read import MessageRead
from app.models.message import Message
from app.models.channel import Channel
from app.models.channel_member import ChannelMember
from app.models.channel_read_cursor import ChannelReadCursor


# ----------------------------------------------------
# VALIDATE MESSAGE ACCESS
# ----------------------------------------------------
async def validate_message_access(db: AsyncSession, message_id, user):

    result = await db.execute(
        select(Message).where(Message.id == message_id)
    )

    message = result.scalar_one_or_none()

    if not message:
        raise Exception("Message not found")

    # channel
    result = await db.execute(
        select(Channel).where(Channel.id == message.channel_id)
    )

    channel = result.scalar_one_or_none()

    if not channel:
        raise Exception("Channel not found")

    # multi tenant
    if channel.company_id != user.company_id:
        raise Exception("Cross company access denied")

    # membership
    member = await db.execute(
        select(ChannelMember)
        .where(ChannelMember.channel_id == channel.id)
        .where(ChannelMember.user_id == user.id)
    )

    if not member.scalar_one_or_none():
        raise Exception("User not part of this channel")

    return message, channel


# ----------------------------------------------------
# MARK MESSAGE READ
# ----------------------------------------------------
async def mark_message_read(db: AsyncSession, message_id, user):

    message, _ = await validate_message_access(db, message_id, user)

    existing = await db.execute(
        select(MessageRead)
        .where(MessageRead.message_id == message_id)
        .where(MessageRead.user_id == user.id)
    )

    if existing.scalar_one_or_none():
        return None

    read = MessageRead(
        message_id=message_id,
        user_id=user.id
    )

    db.add(read)
    await db.commit()

    return read


# ----------------------------------------------------
# BULK READ
# ----------------------------------------------------
async def bulk_mark_read(db: AsyncSession, message_ids, user):

    reads = []

    for message_id in message_ids:

        try:
            message, _ = await validate_message_access(db, message_id, user)
        except Exception:
            continue

        existing = await db.execute(
            select(MessageRead)
            .where(MessageRead.message_id == message_id)
            .where(MessageRead.user_id == user.id)
        )

        if existing.scalar_one_or_none():
            continue

        read = MessageRead(
            message_id=message_id,
            user_id=user.id
        )

        db.add(read)
        reads.append(read)

    await db.commit()

    return reads


# ----------------------------------------------------
# READ STATUS
# ----------------------------------------------------
async def get_read_status(db: AsyncSession, message_id, user):

    message, _ = await validate_message_access(db, message_id, user)

    result = await db.execute(
        select(MessageRead)
        .where(MessageRead.message_id == message_id)
    )

    return result.scalars().all()


# ----------------------------------------------------
# UPDATE CHANNEL READ CURSOR
# ----------------------------------------------------
async def update_read_cursor(db: AsyncSession, user_id, channel_id, message_id):

    result = await db.execute(
        select(ChannelReadCursor)
        .where(ChannelReadCursor.user_id == user_id)
        .where(ChannelReadCursor.channel_id == channel_id)
    )

    cursor = result.scalar_one_or_none()

    if not cursor:

        cursor = ChannelReadCursor(
            user_id=user_id,
            channel_id=channel_id,
            last_read_message_id=message_id
        )

        db.add(cursor)

    else:
        cursor.last_read_message_id = message_id

    await db.commit()

    return cursor


# ----------------------------------------------------
# UNREAD COUNT
# ----------------------------------------------------
async def get_unread_count(db: AsyncSession, user, channel_id):

    # validate channel
    result = await db.execute(
        select(Channel).where(Channel.id == channel_id)
    )

    channel = result.scalar_one_or_none()

    if not channel:
        raise Exception("Channel not found")

    if channel.company_id != user.company_id:
        raise Exception("Cross company access denied")

    member = await db.execute(
        select(ChannelMember)
        .where(ChannelMember.channel_id == channel_id)
        .where(ChannelMember.user_id == user.id)
    )

    if not member.scalar_one_or_none():
        raise Exception("User not part of channel")

    cursor_result = await db.execute(
        select(ChannelReadCursor)
        .where(ChannelReadCursor.user_id == user.id)
        .where(ChannelReadCursor.channel_id == channel_id)
    )

    cursor = cursor_result.scalar_one_or_none()

    if not cursor or not cursor.last_read_message_id:

        result = await db.execute(
            select(func.count(Message.id))
            .where(Message.channel_id == channel_id)
            .where(Message.is_deleted == False)
        )

        return result.scalar()

    result = await db.execute(
        select(func.count(Message.id))
        .where(Message.channel_id == channel_id)
        .where(Message.id > cursor.last_read_message_id)
        .where(Message.is_deleted == False)
    )

    return result.scalar()