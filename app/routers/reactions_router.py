from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.db.session import get_db

from app.models.reaction import Reaction
from app.models.message import Message
from app.models.channel import Channel
from app.models.channel_member import ChannelMember

from app.schemas.reaction_schema import ReactionCreate

from app.core.dependencies import require_roles

router = APIRouter(prefix="/api/v1/messages", tags=["Reactions"])


# ----------------------------------------------------
# COMMON VALIDATION (MULTI TENANT + MEMBERSHIP)
# ----------------------------------------------------
async def validate_message_access(db, message_id, user):

    result = await db.execute(
        select(Message).where(Message.id == message_id)
    )

    message = result.scalar_one_or_none()

    if not message:
        raise HTTPException(404, "Message not found")

    # fetch channel
    result = await db.execute(
        select(Channel).where(Channel.id == message.channel_id)
    )

    channel = result.scalar_one_or_none()

    if not channel:
        raise HTTPException(404, "Channel not found")

    # multi tenant protection
    if channel.company_id != user.company_id:
        raise HTTPException(403, "Access denied (cross company)")

    # membership check
    member = await db.execute(
        select(ChannelMember)
        .where(ChannelMember.channel_id == channel.id)
        .where(ChannelMember.user_id == user.id)
    )

    if not member.scalar_one_or_none():
        raise HTTPException(403, "You are not a member of this channel")

    return message


# ----------------------------------------------------
# ADD REACTION
# ----------------------------------------------------
@router.post("/{message_id}/reactions")
async def add_reaction(
    message_id: str,
    data: ReactionCreate,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_roles(["USER","TEAM_ADMIN","COMPANY_ADMIN"]))
):

    message = await validate_message_access(db, message_id, user)

    # prevent duplicate reaction
    existing = await db.execute(
        select(Reaction)
        .where(Reaction.message_id == message_id)
        .where(Reaction.user_id == user.id)
        .where(Reaction.emoji == data.emoji)
    )

    if existing.scalar_one_or_none():
        raise HTTPException(400, "Reaction already exists")

    reaction = Reaction(
        message_id=message_id,
        user_id=user.id,
        emoji=data.emoji
    )

    db.add(reaction)
    await db.commit()

    return {"message": "reaction added"}


# ----------------------------------------------------
# LIST REACTIONS
# ----------------------------------------------------
@router.get("/{message_id}/reactions")
async def list_reactions(
    message_id: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_roles(["USER","TEAM_ADMIN","COMPANY_ADMIN"]))
):

    await validate_message_access(db, message_id, user)

    result = await db.execute(
        select(Reaction).where(Reaction.message_id == message_id)
    )

    return result.scalars().all()


# ----------------------------------------------------
# REMOVE REACTION
# ----------------------------------------------------
@router.delete("/{message_id}/reactions/{emoji}")
async def remove_reaction(
    message_id: str,
    emoji: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_roles(["USER","TEAM_ADMIN","COMPANY_ADMIN"]))
):

    await validate_message_access(db, message_id, user)

    result = await db.execute(
        select(Reaction)
        .where(Reaction.message_id == message_id)
        .where(Reaction.user_id == user.id)
        .where(Reaction.emoji == emoji)
    )

    reaction = result.scalar_one_or_none()

    if not reaction:
        raise HTTPException(404, "Reaction not found")

    await db.delete(reaction)
    await db.commit()

    return {"message": "reaction removed"}