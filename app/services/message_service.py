from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.message import Message


async def send_message(db: AsyncSession, channel_id, data, user):

    msg = Message(
        channel_id=channel_id,
        user_id=user.id,
        content=data.content,
        parent_id=data.parent_id,
        root_id=data.root_id,
        metadata_=data.metadata.dict() if data.metadata else {}
    )

    db.add(msg)
    await db.commit()
    await db.refresh(msg)

    return msg


async def get_channel_messages(db: AsyncSession, channel_id):

    result = await db.execute(
        select(Message).where(Message.channel_id == channel_id)
    )

    return result.scalars().all()


async def delete_message(db: AsyncSession, message):

    message.is_deleted = True
    await db.commit()

    return message