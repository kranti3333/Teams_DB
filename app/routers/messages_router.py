from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc

from app.db.session import get_db

from app.models.channel import Channel
from app.models.channel_member import ChannelMember
from app.models.message import Message

from app.schemas.message_schema import MessageCreate, MessageResponse, MessageUpdate

from app.core.dependencies import require_roles
from app.core.event_queue import publish_event

from app.services.delivery_service import (
    mark_sent,
    mark_delivered,
    mark_read,
    mark_failed,
    get_delivery_status
)
from app.schemas.ai_schema import (
    AIMessageRequest,
    AITextRequest,
    AIQuestionRequest,
    AITranslateRequest,
    AISummaryRequest
)


from app.schemas.ai_workspace_schema import (
    ReminderRequest,
    LeaveRequest,
    ExpenseRequest,
    TicketRequest
)

from app.services.ai_service import (
    assistant_chat,
    create_reminder_ai,
    request_leave_ai,
    submit_expense_ai,
    create_ticket_ai,
    translate_text
)

from app.websocket.event_broadcast import broadcast_event
from app.bot_engine.bot_manager import BotManager

router = APIRouter(prefix="/api/v1/channels", tags=["Messages"])

bot_manager = BotManager()

# ----------------------------------------------------
# COMMON VALIDATION
# ----------------------------------------------------
async def validate_channel_access(db, channel_id, user):

    result = await db.execute(
        select(Channel).where(Channel.id == channel_id)
    )

    channel = result.scalar_one_or_none()

    if not channel:
        raise HTTPException(404, "Channel not found")

    if channel.company_id != user.company_id:
        raise HTTPException(403, "Channel belongs to another company")

    member = await db.execute(
        select(ChannelMember)
        .where(ChannelMember.channel_id == channel_id)
        .where(ChannelMember.user_id == user.id)
    )

    if not member.scalar_one_or_none():
        raise HTTPException(403, "You are not a member of this channel")

    return channel


# ----------------------------------------------------
# SEND MESSAGE
# ----------------------------------------------------
@router.post("/{channel_id}/messages", response_model=MessageResponse)
async def send_message(
    channel_id: str,
    data: MessageCreate,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_roles(["USER","TEAM_ADMIN","COMPANY_ADMIN"]))
):

    await validate_channel_access(db, channel_id, user)

    msg = Message(
        channel_id=channel_id,
        user_id=user.id,
        content=data.content,
        content_type=data.content_type,

        parent_id=data.parent_id,
        root_id=data.root_id,
        reply_to_message_id=data.reply_to_message_id,

        metadata_=data.metadata.dict() if data.metadata else {},
        is_private=data.is_private,
        is_pinned=data.is_pinned
    )

    db.add(msg)
    await db.commit()
    await db.refresh(msg)

    await mark_sent(db, msg.id, user.id)

    await publish_event(
        "message_events",
        {
            "event": "message_sent",
            "message_id": str(msg.id),
            "channel_id": str(channel_id),
            "content": msg.content,
            "sender_id": str(user.id)
        }
    )

    return msg

# ----------------------------------------------------
# LIST MESSAGES (PAGINATION)
# ----------------------------------------------------
@router.get("/{channel_id}/messages")
async def list_messages(
    channel_id: str,
    limit: int = 50,
    cursor: str | None = None,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_roles(["USER", "TEAM_ADMIN", "COMPANY_ADMIN"]))
):

    await validate_channel_access(db, channel_id, user)

    query = select(Message).where(Message.channel_id == channel_id)

    if cursor:
        query = query.where(Message.id < cursor)

    query = query.order_by(desc(Message.created_at)).limit(limit)

    result = await db.execute(query)

    return result.scalars().all()


# ----------------------------------------------------
# GET MESSAGE
# ----------------------------------------------------
@router.get("/{channel_id}/messages/{message_id}")
async def get_message(
    channel_id: str,
    message_id: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_roles(["USER","TEAM_ADMIN","COMPANY_ADMIN"]))
):

    await validate_channel_access(db, channel_id, user)

    result = await db.execute(
        select(Message)
        .where(Message.id == message_id)
        .where(Message.channel_id == channel_id)
    )

    msg = result.scalar_one_or_none()

    if not msg:
        raise HTTPException(404, "Message not found")

    return msg


# ----------------------------------------------------
# EDIT MESSAGE
# ----------------------------------------------------
@router.put("/{channel_id}/messages/{message_id}")
async def edit_message(
    channel_id: str,
    message_id: str,
    data: MessageUpdate,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_roles(["USER","TEAM_ADMIN","COMPANY_ADMIN"]))
):

    await validate_channel_access(db, channel_id, user)

    result = await db.execute(select(Message).where(Message.id == message_id))
    msg = result.scalar_one_or_none()

    if not msg:
        raise HTTPException(404, "Message not found")

    if msg.sender_id != user.id and user.role not in ["TEAM_ADMIN", "COMPANY_ADMIN"]:
        raise HTTPException(403, "You cannot edit this message")

    msg.edit_history = msg.edit_history + [{"content": msg.content}]
    msg.content = data.content
    msg.is_edited = True

    await db.commit()

    await broadcast_event(
        channel_id,
        {
            "event": "message_edited",
            "message_id": message_id
        }
    )

    return msg


# ----------------------------------------------------
# DELETE MESSAGE
# ----------------------------------------------------
@router.delete("/{channel_id}/messages/{message_id}")
async def delete_message(
    channel_id: str,
    message_id: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_roles(["USER","TEAM_ADMIN","COMPANY_ADMIN"]))
):

    await validate_channel_access(db, channel_id, user)

    result = await db.execute(select(Message).where(Message.id == message_id))
    msg = result.scalar_one_or_none()

    if not msg:
        raise HTTPException(404, "Message not found")

    if msg.sender_id != user.id and user.role not in ["TEAM_ADMIN","COMPANY_ADMIN"]:
        raise HTTPException(403, "You cannot delete this message")

    msg.is_deleted = True
    await db.commit()

    await broadcast_event(
        channel_id,
        {
            "event": "message_deleted",
            "message_id": message_id
        }
    )

    return {"message": "deleted"}


# ----------------------------------------------------
# THREAD MESSAGES
# ----------------------------------------------------
@router.get("/{channel_id}/messages/{message_id}/thread")
async def get_thread_messages(
    channel_id: str,
    message_id: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_roles(["USER","TEAM_ADMIN","COMPANY_ADMIN"]))
):

    await validate_channel_access(db, channel_id, user)

    result = await db.execute(
        select(Message)
        .where(Message.parent_message_id == message_id)
        .order_by(Message.created_at)
    )

    return result.scalars().all()


# ----------------------------------------------------
# PIN MESSAGE
# ----------------------------------------------------
@router.post("/{channel_id}/messages/{message_id}/pin")
async def pin_message(
    channel_id: str,
    message_id: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_roles(["TEAM_ADMIN","COMPANY_ADMIN"]))
):

    result = await db.execute(select(Message).where(Message.id == message_id))
    msg = result.scalar_one_or_none()

    if not msg:
        raise HTTPException(404, "Message not found")

    msg.is_pinned = True
    await db.commit()

    return {"message": "message pinned"}


# ----------------------------------------------------
# UNPIN MESSAGE
# ----------------------------------------------------
@router.post("/{channel_id}/messages/{message_id}/unpin")
async def unpin_message(
    channel_id: str,
    message_id: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_roles(["TEAM_ADMIN","COMPANY_ADMIN"]))
):

    result = await db.execute(select(Message).where(Message.id == message_id))
    msg = result.scalar_one_or_none()

    if not msg:
        raise HTTPException(404, "Message not found")

    msg.is_pinned = False
    await db.commit()

    return {"message": "message unpinned"}


# ----------------------------------------------------
# FORWARD MESSAGE
# ----------------------------------------------------
@router.post("/{channel_id}/messages/{message_id}/forward")
async def forward_message(
    channel_id: str,
    message_id: str,
    target_channel: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_roles(["USER","TEAM_ADMIN","COMPANY_ADMIN"]))
):

    await validate_channel_access(db, channel_id, user)

    result = await db.execute(select(Message).where(Message.id == message_id))
    msg = result.scalar_one()

    new_msg = Message(
        channel_id=target_channel,
        sender_id=user.id,
        content=msg.content
    )

    db.add(new_msg)
    await db.commit()

    return {"message": "forwarded"}


# ----------------------------------------------------
# SEARCH MESSAGES
# ----------------------------------------------------
@router.post("/{channel_id}/messages/search")
async def search_messages(
    channel_id: str,
    keyword: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_roles(["USER","TEAM_ADMIN","COMPANY_ADMIN"]))
):

    await validate_channel_access(db, channel_id, user)

    result = await db.execute(
        select(Message)
        .where(Message.channel_id == channel_id)
        .where(Message.content.ilike(f"%{keyword}%"))
        .order_by(desc(Message.created_at))
    )

    return result.scalars().all()


# ----------------------------------------------------
# DELIVERY STATUS
# ----------------------------------------------------
@router.post("/{channel_id}/messages/{message_id}/delivered")
async def message_delivered(
    channel_id: str,
    message_id: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_roles(["USER","TEAM_ADMIN","COMPANY_ADMIN"]))
):

    delivery = await mark_delivered(db, message_id, user.id)

    await broadcast_event(
        channel_id,
        {
            "event": "message_delivered",
            "message_id": message_id,
            "user_id": str(user.id)
        }
    )

    return {"status": delivery.status}


@router.post("/{channel_id}/messages/{message_id}/read")
async def message_read(
    channel_id: str,
    message_id: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_roles(["USER","TEAM_ADMIN","COMPANY_ADMIN"]))
):

    delivery = await mark_read(db, message_id, user.id)

    await broadcast_event(
        channel_id,
        {
            "event": "message_read",
            "message_id": message_id,
            "user_id": str(user.id)
        }
    )

    return {"status": delivery.status}


@router.post("/{channel_id}/messages/{message_id}/failed")
async def message_failed(
    channel_id: str,
    message_id: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_roles(["USER","TEAM_ADMIN","COMPANY_ADMIN"]))
):

    delivery = await mark_failed(db, message_id, user.id)

    await broadcast_event(
        channel_id,
        {
            "event": "message_failed",
            "message_id": message_id,
            "user_id": str(user.id)
        }
    )

    return {"status": delivery.status}


@router.get("/{channel_id}/messages/{message_id}/delivery-status")
async def delivery_status(
    channel_id: str,
    message_id: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_roles(["USER","TEAM_ADMIN","COMPANY_ADMIN"]))
):

    deliveries = await get_delivery_status(db, message_id)

    return deliveries

# ====================================================
# AI FEATURES
# ====================================================

# ----------------------------------------------------
# AI ASSISTANT
# ----------------------------------------------------
@router.post("/{channel_id}/ai/assistant")
async def ai_assistant(
    channel_id: str,
    data: AIMessageRequest,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_roles(["USER","TEAM_ADMIN","COMPANY_ADMIN"]))
):

    await validate_channel_access(db, channel_id, user)

    response = await assistant_chat(data.message)

    bot_msg = Message(
        channel_id=channel_id,
        user_id=user.id,
        content=response,
        is_bot_message=True
    )

    db.add(bot_msg)
    await db.commit()
    await db.refresh(bot_msg)

    return bot_msg

# ----------------------------------------------------
# SMART REPLY SUGGESTIONS
# ----------------------------------------------------
@router.post("/{channel_id}/ai/smart-reply")
async def smart_reply(
    channel_id: str,
    message: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_roles(["USER","TEAM_ADMIN","COMPANY_ADMIN"]))
):

    await validate_channel_access(db, channel_id, user)

    suggestions = await bot_manager.execute("smart_reply", message)

    return {
        "suggestions": suggestions
    }


# ----------------------------------------------------
# SENTIMENT ANALYSIS
# ----------------------------------------------------
@router.post("/{channel_id}/ai/sentiment")
async def sentiment_analysis(
    channel_id: str,
    text: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_roles(["USER","TEAM_ADMIN","COMPANY_ADMIN"]))
):

    await validate_channel_access(db, channel_id, user)

    result = await bot_manager.execute("sentiment", text)

    return {
        "sentiment": result
    }


# ----------------------------------------------------
# DOCUMENT ANALYSIS
# ----------------------------------------------------
@router.post("/{channel_id}/ai/document")
async def document_analysis(
    channel_id: str,
    text: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_roles(["USER","TEAM_ADMIN","COMPANY_ADMIN"]))
):

    await validate_channel_access(db, channel_id, user)

    result = await bot_manager.execute("document", text)

    return {
        "analysis": result
    }


# ----------------------------------------------------
# KNOWLEDGE BOT
# ----------------------------------------------------
@router.post("/{channel_id}/ai/knowledge")
async def knowledge_bot(
    channel_id: str,
    question: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_roles(["USER","TEAM_ADMIN","COMPANY_ADMIN"]))
):

    await validate_channel_access(db, channel_id, user)

    result = await bot_manager.execute("knowledge", question)

    return {
        "answer": result
    }


# ----------------------------------------------------
# HR BOT
# ----------------------------------------------------
@router.post("/{channel_id}/ai/hr")
async def hr_bot(
    channel_id: str,
    question: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_roles(["USER","TEAM_ADMIN","COMPANY_ADMIN"]))
):

    await validate_channel_access(db, channel_id, user)

    result = await bot_manager.execute("hr", question)

    return {
        "response": result
    }


# ----------------------------------------------------
# TRANSLATION
# ----------------------------------------------------
@router.post("/{channel_id}/ai/translate")
async def translate(
    channel_id: str,
    data: AITranslateRequest,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_roles(["USER","TEAM_ADMIN","COMPANY_ADMIN"]))
):

    await validate_channel_access(db, channel_id, user)

    result = await translate_text({
        "text": data.text,
        "language": data.language
    })

    return {"translated": result}


# ----------------------------------------------------
# TEXT SUMMARY
# ----------------------------------------------------
@router.post("/{channel_id}/ai/summary")
async def summarize_text(
    channel_id: str,
    text: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_roles(["USER","TEAM_ADMIN","COMPANY_ADMIN"]))
):

    await validate_channel_access(db, channel_id, user)

    result = await bot_manager.execute("summary", text)

    return {
        "summary": result
    }


# ====================================================
# WORKSPACE AI FEATURES
# ====================================================

# ----------------------------------------------------
# CREATE REMINDER
# ----------------------------------------------------
@router.post("/{channel_id}/ai/reminder")
async def ai_reminder(
    channel_id: str,
    data: ReminderRequest,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_roles(["USER","TEAM_ADMIN","COMPANY_ADMIN"]))
):

    await validate_channel_access(db, channel_id, user)

    result = await create_reminder_ai(data.message)

    return {
        "channel_id": channel_id,
        "reminder": result
    }


# ----------------------------------------------------
# LEAVE REQUEST BOT
# ----------------------------------------------------
@router.post("/{channel_id}/ai/leave")
async def ai_leave_request(
    channel_id: str,
    data: LeaveRequest,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_roles(["USER","TEAM_ADMIN","COMPANY_ADMIN"]))
):

    await validate_channel_access(db, channel_id, user)

    result = await request_leave_ai(data.message)

    return {
        "channel_id": channel_id,
        "leave_request": result
    }


# ----------------------------------------------------
# EXPENSE SUBMISSION BOT
# ----------------------------------------------------
@router.post("/{channel_id}/ai/expense")
async def ai_expense(
    channel_id: str,
    data: ExpenseRequest,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_roles(["USER","TEAM_ADMIN","COMPANY_ADMIN"]))
):

    await validate_channel_access(db, channel_id, user)

    result = await submit_expense_ai(data.message)

    return {
        "channel_id": channel_id,
        "expense": result
    }


# ----------------------------------------------------
# IT SUPPORT TICKET BOT
# ----------------------------------------------------
@router.post("/{channel_id}/ai/ticket")
async def ai_ticket(
    channel_id: str,
    data: TicketRequest,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_roles(["USER","TEAM_ADMIN","COMPANY_ADMIN"]))
):

    await validate_channel_access(db, channel_id, user)

    result = await create_ticket_ai(data.issue)

    return {
        "channel_id": channel_id,
        "ticket": result
    }