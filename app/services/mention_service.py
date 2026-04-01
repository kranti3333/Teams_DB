from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update

from app.models.mention import Mention
from app.models.message import Message
from app.models.channel import Channel
from app.models.channel_member import ChannelMember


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

    result = await db.execute(
        select(Channel).where(Channel.id == message.channel_id)
    )

    channel = result.scalar_one_or_none()

    if not channel:
        raise Exception("Channel not found")

    # multi tenant validation
    if channel.company_id != user.company_id:
        raise Exception("Cross company access denied")

    member = await db.execute(
        select(ChannelMember)
        .where(ChannelMember.channel_id == channel.id)
        .where(ChannelMember.user_id == user.id)
    )

    if not member.scalar_one_or_none():
        raise Exception("User not in channel")

    return message


# ----------------------------------------------------
# CREATE MENTIONS
# ----------------------------------------------------
async def create_mentions(db: AsyncSession, message_id, user_ids):

    mentions = []

    for uid in user_ids:

        mention = Mention(
            message_id=message_id,
            mentioned_user_id=uid
        )

        db.add(mention)
        mentions.append(mention)

    await db.commit()

    return mentions


# ----------------------------------------------------
# GET USER MENTIONS
# ----------------------------------------------------
async def get_mentions(db: AsyncSession, user):

    result = await db.execute(
        select(Mention)
        .where(Mention.mentioned_user_id == user.id)
        .order_by(Mention.created_at.desc())
    )

    return result.scalars().all()


# ----------------------------------------------------
# GET UNREAD MENTIONS
# ----------------------------------------------------
async def get_unread_mentions(db: AsyncSession, user):

    result = await db.execute(
        select(Mention)
        .where(Mention.mentioned_user_id == user.id)
        .where(Mention.is_read == False)
        .order_by(Mention.created_at.desc())
    )

    return result.scalars().all()


# ----------------------------------------------------
# MARK MENTION READ
# ----------------------------------------------------
async def mark_mention_read(db: AsyncSession, mention_id, user):

    result = await db.execute(
        select(Mention).where(Mention.id == mention_id)
    )

    mention = result.scalar_one_or_none()

    if not mention:
        raise Exception("Mention not found")

    if mention.mentioned_user_id != user.id:
        raise Exception("Access denied")

    mention.is_read = True

    await db.commit()

    return mention


# ----------------------------------------------------
# MARK ALL READ
# ----------------------------------------------------
async def mark_all_mentions_read(db: AsyncSession, user):

    await db.execute(
        update(Mention)
        .where(Mention.mentioned_user_id == user.id)
        .values(is_read=True)
    )

    await db.commit()

    return True