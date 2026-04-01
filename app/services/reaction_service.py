from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.reaction import Reaction


async def add_reaction(db: AsyncSession, message_id, user_id, emoji):

    existing = await db.execute(
        select(Reaction)
        .where(Reaction.message_id == message_id)
        .where(Reaction.user_id == user_id)
        .where(Reaction.emoji == emoji)
    )

    if existing.scalar_one_or_none():
        return None

    reaction = Reaction(
        message_id=message_id,
        user_id=user_id,
        emoji=emoji
    )

    db.add(reaction)
    await db.commit()

    return reaction


async def list_reactions(db: AsyncSession, message_id):

    result = await db.execute(
        select(Reaction).where(Reaction.message_id == message_id)
    )

    return result.scalars().all()


async def remove_reaction(db: AsyncSession, message_id, user_id, emoji):

    result = await db.execute(
        select(Reaction)
        .where(Reaction.message_id == message_id)
        .where(Reaction.user_id == user_id)
        .where(Reaction.emoji == emoji)
    )

    reaction = result.scalar_one_or_none()

    if reaction:
        await db.delete(reaction)
        await db.commit()

    return reaction