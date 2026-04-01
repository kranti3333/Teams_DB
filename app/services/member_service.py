from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.channel_member import ChannelMember
from app.core.constants import SYSTEM_ROLES


async def add_member(db: AsyncSession, channel_id, user_id, role):

    if role not in SYSTEM_ROLES:
        raise Exception("Invalid role")

    member = ChannelMember(
        channel_id=channel_id,
        user_id=user_id,
        role=role,
        status="active"
    )

    db.add(member)
    await db.commit()
    await db.refresh(member)

    return member


async def list_members(db: AsyncSession, channel_id):

    result = await db.execute(
        select(ChannelMember).where(ChannelMember.channel_id == channel_id)
    )

    return result.scalars().all()


async def update_member_role(db: AsyncSession, member, role):

    if role not in SYSTEM_ROLES:
        raise Exception("Invalid role")

    member.role = role

    await db.commit()
    await db.refresh(member)

    return member