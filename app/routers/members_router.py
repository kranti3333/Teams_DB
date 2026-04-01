from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.dependencies import get_current_user, require_roles
from app.db.session import get_db

from app.models.channel import Channel
from app.models.channel_member import ChannelMember
from app.models.user import User

from app.schemas.channel_member_schema import ChannelMemberAdd

from app.services.member_service import (
    add_member,
    list_members,
    update_member_role
)

router = APIRouter(prefix="/api/v1/channels", tags=["Channel Members"])

VALID_ROLES = [
    "COMPANY_ADMIN",
    "TEAM_ADMIN",
    "USER",
    "GUEST",
    "CLIENT"
]


# -----------------------------------------------------
# ADD MEMBER
# -----------------------------------------------------
@router.post("/{channel_id}/members")
async def add_member_endpoint(
    channel_id: str,
    data: ChannelMemberAdd,
    db: AsyncSession = Depends(get_db),
    admin=Depends(require_roles(["TEAM_ADMIN", "COMPANY_ADMIN"]))
):

    # validate role
    if data.role not in VALID_ROLES:
        raise HTTPException(400, "Invalid role")

    # check channel
    result = await db.execute(
        select(Channel).where(Channel.id == channel_id)
    )
    channel = result.scalar_one_or_none()

    if not channel:
        raise HTTPException(404, "Channel not found")

    # check user
    user_result = await db.execute(
        select(User).where(User.id == data.user_id)
    )
    target_user = user_result.scalar_one_or_none()

    if not target_user:
        raise HTTPException(404, "User not found")

    # company isolation
    if target_user.company_id != admin.company_id:
        raise HTTPException(403, "User belongs to another company")

    # prevent duplicates
    existing = await db.execute(
        select(ChannelMember)
        .where(ChannelMember.channel_id == channel_id)
        .where(ChannelMember.user_id == data.user_id)
    )

    if existing.scalar_one_or_none():
        raise HTTPException(400, "User already member")

    member = await add_member(
        db,
        channel_id,
        data.user_id,
        data.role
    )

    return {
        "id": str(member.id),
        "channel_id": str(member.channel_id),
        "user_id": str(member.user_id),
        "role": member.role,
        "status": member.status
    }


# -----------------------------------------------------
# LIST MEMBERS
# -----------------------------------------------------
@router.get("/{channel_id}/members")
async def list_members_endpoint(
    channel_id: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_roles(["USER", "TEAM_ADMIN", "COMPANY_ADMIN"]))
):

    members = await list_members(db, channel_id)

    return members


# -----------------------------------------------------
# BULK ADD MEMBERS
# -----------------------------------------------------
@router.post("/{channel_id}/members/bulk")
async def bulk_add_members(
    channel_id: str,
    users: list[str],
    db: AsyncSession = Depends(get_db),
    admin=Depends(require_roles(["TEAM_ADMIN", "COMPANY_ADMIN"]))
):

    added_members = []

    for user_id in users:

        result = await db.execute(
            select(User).where(User.id == user_id)
        )
        target_user = result.scalar_one_or_none()

        if not target_user:
            continue

        if target_user.company_id != admin.company_id:
            continue

        member = await add_member(
            db,
            channel_id,
            user_id,
            target_user.role
        )

        added_members.append(member)

    return {
        "message": "members added",
        "count": len(added_members)
    }


# -----------------------------------------------------
# GET MEMBER
# -----------------------------------------------------
@router.get("/{channel_id}/members/{user_id}")
async def get_member(
    channel_id: str,
    user_id: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_roles(["USER","TEAM_ADMIN","COMPANY_ADMIN"]))
):

    result = await db.execute(
        select(ChannelMember)
        .where(ChannelMember.channel_id == channel_id)
        .where(ChannelMember.user_id == user_id)
    )

    member = result.scalar_one_or_none()

    if not member:
        raise HTTPException(404, "Member not found")

    return {
        "id": str(member.id),
        "channel_id": str(member.channel_id),
        "user_id": str(member.user_id),
        "role": member.role,
        "status": member.status
    }


# -----------------------------------------------------
# UPDATE MEMBER ROLE
# -----------------------------------------------------
@router.put("/{channel_id}/members/{user_id}")
async def update_member(
    channel_id: str,
    user_id: str,
    role: str,
    db: AsyncSession = Depends(get_db),
    admin=Depends(require_roles(["TEAM_ADMIN","COMPANY_ADMIN"]))
):

    if role not in VALID_ROLES:
        raise HTTPException(400, "Invalid role")

    result = await db.execute(
        select(ChannelMember)
        .where(ChannelMember.channel_id == channel_id)
        .where(ChannelMember.user_id == user_id)
    )

    member = result.scalar_one_or_none()

    if not member:
        raise HTTPException(404, "Member not found")

    member = await update_member_role(db, member, role)

    return {
        "id": str(member.id),
        "channel_id": str(member.channel_id),
        "user_id": str(member.user_id),
        "role": member.role,
        "status": member.status
    }


# -----------------------------------------------------
# REMOVE MEMBER
# -----------------------------------------------------
@router.delete("/{channel_id}/members/{user_id}")
async def remove_member(
    channel_id: str,
    user_id: str,
    db: AsyncSession = Depends(get_db),
    admin=Depends(require_roles(["TEAM_ADMIN","COMPANY_ADMIN"]))
):

    result = await db.execute(
        select(ChannelMember)
        .where(ChannelMember.channel_id == channel_id)
        .where(ChannelMember.user_id == user_id)
    )

    member = result.scalar_one_or_none()

    if not member:
        raise HTTPException(404, "Member not found")

    await db.delete(member)
    await db.commit()

    return {"message": "member removed"}


# -----------------------------------------------------
# ACCEPT INVITATION
# -----------------------------------------------------
@router.post("/{channel_id}/members/{user_id}/accept-invitation")
async def accept_invite(
    channel_id: str,
    user_id: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(get_current_user)
):

    if str(user.id) != user_id:
        raise HTTPException(403, "You can only accept your own invitation")

    result = await db.execute(
        select(ChannelMember)
        .where(ChannelMember.channel_id == channel_id)
        .where(ChannelMember.user_id == user_id)
    )

    member = result.scalar_one_or_none()

    if not member:
        raise HTTPException(404, "Invitation not found")

    member.status = "active"

    await db.commit()

    return {
        "id": str(member.id),
        "channel_id": str(member.channel_id),
        "user_id": str(member.user_id),
        "role": member.role,
        "status": member.status
    }


# -----------------------------------------------------
# JOIN PUBLIC CHANNEL
# -----------------------------------------------------
@router.post("/{channel_id}/members/join")
async def join_public_channel(
    channel_id: str,
    user=Depends(require_roles(["USER","TEAM_ADMIN","COMPANY_ADMIN"])),
    db: AsyncSession = Depends(get_db)
):

    result = await db.execute(
        select(Channel).where(Channel.id == channel_id)
    )
    channel = result.scalar_one_or_none()

    if not channel:
        raise HTTPException(404, "Channel not found")

    if channel.is_private:
        raise HTTPException(403, "Private channel")

    existing = await db.execute(
        select(ChannelMember)
        .where(ChannelMember.channel_id == channel_id)
        .where(ChannelMember.user_id == user.id)
    )

    if existing.scalar_one_or_none():
        return {"message": "Already a member"}

    member = await add_member(
        db,
        channel_id,
        user.id,
        user.role
    )

    return {
        "id": str(member.id),
        "channel_id": str(member.channel_id),
        "user_id": str(member.user_id),
        "role": member.role,
        "status": member.status
    }