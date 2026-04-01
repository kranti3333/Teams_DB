from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.db.session import get_db

from app.models.attachment import Attachment
from app.models.message import Message
from app.models.channel import Channel
from app.models.channel_member import ChannelMember

from app.models.user import User
from app.schemas.attachment_schema import AttachmentCreate

from app.services.attachment_service import create_attachment

from app.core.dependencies import require_roles
from app.services.ai_service import document_analysis
from app.schemas.ai_schema import AITextRequest


router = APIRouter(prefix="/api/v1/messages", tags=["Attachments"])


# ----------------------------------------------------
# COMMON VALIDATION (MULTI TENANT + MEMBERSHIP)
# ----------------------------------------------------
async def validate_message_access(db: AsyncSession, message_id: str, user):

    # check message
    result = await db.execute(
        select(Message).where(Message.id == message_id)
    )
    message = result.scalar_one_or_none()

    if not message:
        raise HTTPException(status_code=404, detail="Message not found")

    # fetch channel
    result = await db.execute(
        select(Channel).where(Channel.id == message.channel_id)
    )
    channel = result.scalar_one_or_none()

    if not channel:
        raise HTTPException(status_code=404, detail="Channel not found")

    # multi-tenant security
    if channel.company_id != user.company_id:
        raise HTTPException(status_code=403, detail="Cross company access denied")

    # membership validation
    result = await db.execute(
        select(ChannelMember).where(
            ChannelMember.channel_id == channel.id,
            ChannelMember.user_id == user.id
        )
    )

    member = result.scalar_one_or_none()

    if not member:
        raise HTTPException(status_code=403, detail="You are not a member of this channel")

    return message


# ----------------------------------------------------
# UPLOAD ATTACHMENT
# ----------------------------------------------------
@router.post("/{message_id}/attachments")
async def upload_attachment(
    message_id: str,
    data: AttachmentCreate,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_roles(["USER","TEAM_ADMIN","COMPANY_ADMIN"]))
):

    message = await validate_message_access(db, message_id, user)

    attachment = await create_attachment(db, message_id, data)

    return {
        "message": "attachment uploaded",
        "attachment": {
            "id": str(attachment.id),
            "message_id": str(message.id),
            "file_name": attachment.file_name,
            "file_type": attachment.file_type,
            "file_url": attachment.file_url
        }
    }


# ----------------------------------------------------
# SEND FILE DIRECTLY (WITHOUT EXISTING MESSAGE)
# ----------------------------------------------------
@router.post("/channels/{channel_id}/files")
async def send_file(
    channel_id: str,
    data: AttachmentCreate,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_roles(["USER","TEAM_ADMIN","COMPANY_ADMIN"]))
):

    # fetch channel
    result = await db.execute(
        select(Channel).where(Channel.id == channel_id)
    )

    channel = result.scalar_one_or_none()

    if not channel:
        raise HTTPException(404, "Channel not found")

    # multi tenant check
    if channel.company_id != user.company_id:
        raise HTTPException(403, "Cross company access denied")

    # membership check
    member = await db.execute(
        select(ChannelMember)
        .where(ChannelMember.channel_id == channel_id)
        .where(ChannelMember.user_id == user.id)
    )

    if not member.scalar_one_or_none():
        raise HTTPException(403, "Not a channel member")

    # create message automatically
    msg = Message(
        channel_id=channel_id,
        user_id=user.id,
        content="",
        content_type="file"
    )

    db.add(msg)
    await db.commit()
    await db.refresh(msg)

    # create attachment
    attachment = Attachment(
        message_id=msg.id,
        file_name=data.file_name,
        file_type=data.file_type,
        file_url=data.file_url
    )

    db.add(attachment)
    await db.commit()
    await db.refresh(attachment)

    return {
        "message": "file sent",
        "message_id": str(msg.id),
        "attachment": {
            "id": str(attachment.id),
            "file_name": attachment.file_name,
            "file_type": attachment.file_type,
            "file_url": attachment.file_url
        }
    }

# ==================================================
# send file to direct user
# ==================================================
@router.post("/dm/{target_user_id}/files")
async def send_direct_file(
    target_user_id: str,
    data: AttachmentCreate,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_roles(["USER","TEAM_ADMIN","COMPANY_ADMIN"]))
):

    # check target user
    result = await db.execute(
        select(User).where(User.id == target_user_id)
    )

    target = result.scalar_one_or_none()

    if not target:
        raise HTTPException(404, "User not found")

    if target.company_id != user.company_id:
        raise HTTPException(403, "Cross company messaging not allowed")

    # check existing DM channel
    result = await db.execute(
        select(Channel)
        .join(ChannelMember)
        .where(Channel.type == "direct")
        .where(ChannelMember.user_id.in_([user.id, target_user_id]))
    )

    channel = result.scalar_one_or_none()

    # create DM channel if not exists
    if not channel:

        channel = Channel(
            type="direct",
            name="dm"
        )

        db.add(channel)
        await db.commit()
        await db.refresh(channel)

        db.add_all([
            ChannelMember(channel_id=channel.id, user_id=user.id),
            ChannelMember(channel_id=channel.id, user_id=target_user_id)
        ])

        await db.commit()

    # create message
    msg = Message(
        channel_id=channel.id,
        user_id=user.id,
        content="",
        content_type="file"
    )

    db.add(msg)
    await db.commit()
    await db.refresh(msg)

    # create attachment
    attachment = Attachment(
        message_id=msg.id,
        file_name=data.file_name,
        file_type=data.file_type,
        file_url=data.file_url
    )

    db.add(attachment)
    await db.commit()

    return {
        "message": "file sent",
        "channel_id": str(channel.id),
        "message_id": str(msg.id),
        "file": {
            "file_name": data.file_name,
            "file_url": data.file_url
        }
    }

# ----------------------------------------------------
# LIST ATTACHMENTS
# ----------------------------------------------------
@router.get("/{message_id}/attachments")
async def list_attachments(
    message_id: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_roles(["USER","TEAM_ADMIN","COMPANY_ADMIN"]))
):

    await validate_message_access(db, message_id, user)

    result = await db.execute(
        select(Attachment).where(Attachment.message_id == message_id)
    )

    attachments = result.scalars().all()

    return {
        "message_id": message_id,
        "attachments": [
            {
                "id": str(att.id),
                "file_name": att.file_name,
                "file_type": att.file_type,
                "file_url": att.file_url
            }
            for att in attachments
        ]
    }


# ----------------------------------------------------
# GET ATTACHMENT
# ----------------------------------------------------
@router.get("/{message_id}/attachments/{attachment_id}")
async def get_attachment(
    message_id: str,
    attachment_id: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_roles(["USER","TEAM_ADMIN","COMPANY_ADMIN"]))
):

    await validate_message_access(db, message_id, user)

    result = await db.execute(
        select(Attachment).where(
            Attachment.id == attachment_id,
            Attachment.message_id == message_id
        )
    )

    attachment = result.scalar_one_or_none()

    if not attachment:
        raise HTTPException(status_code=404, detail="Attachment not found")

    return {
        "id": str(attachment.id),
        "message_id": str(message_id),
        "file_name": attachment.file_name,
        "file_type": attachment.file_type,
        "file_url": attachment.file_url
    }


# ----------------------------------------------------
# DELETE ATTACHMENT
# ----------------------------------------------------
@router.delete("/{message_id}/attachments/{attachment_id}")
async def delete_attachment(
    message_id: str,
    attachment_id: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_roles(["USER","TEAM_ADMIN","COMPANY_ADMIN"]))
):

    await validate_message_access(db, message_id, user)

    result = await db.execute(
        select(Attachment).where(
            Attachment.id == attachment_id,
            Attachment.message_id == message_id
        )
    )

    attachment = result.scalar_one_or_none()

    if not attachment:
        raise HTTPException(status_code=404, detail="Attachment not found")

    await db.delete(attachment)
    await db.commit()

    return {
        "message": "attachment deleted",
        "attachment_id": attachment_id
    }

# =====================================================
# AI DOCUMENT ANALYSIS
# =====================================================

@router.post("/{message_id}/attachments/{attachment_id}/ai/analyze")
async def analyze_attachment(
    message_id: str,
    attachment_id: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_roles(["USER","TEAM_ADMIN","COMPANY_ADMIN"]))
):

    message = await validate_message_access(db, message_id, user)

    result = await db.execute(
        select(Attachment).where(Attachment.id == attachment_id)
    )

    attachment = result.scalar_one_or_none()

    if not attachment:
        raise HTTPException(404, "Attachment not found")

    analysis = await document_analysis(attachment.file_url)

    return {
        "attachment_id": attachment_id,
        "analysis": analysis
    }