from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime

from app.models.presence import UserPresence


# ----------------------------------------------------
# GET PRESENCE
# ----------------------------------------------------
async def get_presence(db: AsyncSession, user_id):

    result = await db.execute(
        select(UserPresence).where(UserPresence.user_id == user_id)
    )

    return result.scalar_one_or_none()


# ----------------------------------------------------
# UPDATE PRESENCE
# ----------------------------------------------------
async def update_presence(db: AsyncSession, user_id, status):

    result = await db.execute(
        select(UserPresence).where(UserPresence.user_id == user_id)
    )

    presence = result.scalar_one_or_none()

    if not presence:

        presence = UserPresence(
            user_id=user_id,
            status=status
        )

        db.add(presence)

    else:
        presence.status = status
        presence.last_seen = datetime.utcnow()

    await db.commit()

    return presence


# ----------------------------------------------------
# SET CUSTOM STATUS
# ----------------------------------------------------
async def set_custom_status(db: AsyncSession, user_id, text, emoji):

    result = await db.execute(
        select(UserPresence).where(UserPresence.user_id == user_id)
    )

    presence = result.scalar_one_or_none()

    if not presence:
        presence = UserPresence(user_id=user_id)
        db.add(presence)

    presence.custom_status_text = text
    presence.custom_status_emoji = emoji
    presence.last_seen = datetime.utcnow()

    await db.commit()

    return presence