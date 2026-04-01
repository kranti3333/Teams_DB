from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.bookmark import Bookmark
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

    # multi tenant protection
    if channel.company_id != user.company_id:
        raise Exception("Cross company access denied")

    # membership validation
    member = await db.execute(
        select(ChannelMember)
        .where(ChannelMember.channel_id == channel.id)
        .where(ChannelMember.user_id == user.id)
    )

    if not member.scalar_one_or_none():
        raise Exception("User not part of this channel")

    return message


# ----------------------------------------------------
# CREATE BOOKMARK
# ----------------------------------------------------
async def create_bookmark(db: AsyncSession, message_id, user):

    await validate_message_access(db, message_id, user)

    existing = await db.execute(
        select(Bookmark)
        .where(Bookmark.message_id == message_id)
        .where(Bookmark.user_id == user.id)
    )

    if existing.scalar_one_or_none():
        return None

    bookmark = Bookmark(
        message_id=message_id,
        user_id=user.id
    )

    db.add(bookmark)
    await db.commit()
    await db.refresh(bookmark)

    return bookmark


# ----------------------------------------------------
# LIST BOOKMARKS
# ----------------------------------------------------
async def list_bookmarks(db: AsyncSession, user):

    result = await db.execute(
        select(Bookmark)
        .where(Bookmark.user_id == user.id)
    )

    return result.scalars().all()


# ----------------------------------------------------
# GET BOOKMARK
# ----------------------------------------------------
async def get_bookmark(db: AsyncSession, bookmark_id, user):

    result = await db.execute(
        select(Bookmark).where(Bookmark.id == bookmark_id)
    )

    bookmark = result.scalar_one_or_none()

    if not bookmark:
        raise Exception("Bookmark not found")

    if bookmark.user_id != user.id:
        raise Exception("Access denied")

    return bookmark


# ----------------------------------------------------
# UPDATE BOOKMARK
# ----------------------------------------------------
async def update_bookmark(db: AsyncSession, bookmark_id, message_id, user):

    result = await db.execute(
        select(Bookmark).where(Bookmark.id == bookmark_id)
    )

    bookmark = result.scalar_one_or_none()

    if not bookmark:
        raise Exception("Bookmark not found")

    if bookmark.user_id != user.id:
        raise Exception("Access denied")

    await validate_message_access(db, message_id, user)

    bookmark.message_id = message_id

    await db.commit()
    await db.refresh(bookmark)

    return bookmark


# ----------------------------------------------------
# DELETE BOOKMARK
# ----------------------------------------------------
async def delete_bookmark(db: AsyncSession, bookmark_id, user):

    result = await db.execute(
        select(Bookmark).where(Bookmark.id == bookmark_id)
    )

    bookmark = result.scalar_one_or_none()

    if not bookmark:
        raise Exception("Bookmark not found")

    if bookmark.user_id != user.id:
        raise Exception("Access denied")

    await db.delete(bookmark)
    await db.commit()

    return bookmark