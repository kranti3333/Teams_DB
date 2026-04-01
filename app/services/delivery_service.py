from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime

from app.models.message_delivery import MessageDelivery


async def mark_sent(db: AsyncSession, message_id, user_id):

    delivery = MessageDelivery(
        message_id=message_id,
        user_id=user_id,
        status="sent"
    )

    db.add(delivery)
    await db.commit()

    return delivery


async def mark_delivered(db: AsyncSession, message_id, user_id):

    result = await db.execute(
        select(MessageDelivery)
        .where(MessageDelivery.message_id == message_id)
        .where(MessageDelivery.user_id == user_id)
    )

    delivery = result.scalar_one_or_none()

    if delivery:
        delivery.status = "delivered"
        delivery.updated_at = datetime.utcnow()
        await db.commit()

    return delivery


async def mark_read(db: AsyncSession, message_id, user_id):

    result = await db.execute(
        select(MessageDelivery)
        .where(MessageDelivery.message_id == message_id)
        .where(MessageDelivery.user_id == user_id)
    )

    delivery = result.scalar_one_or_none()

    if delivery:
        delivery.status = "read"
        delivery.updated_at = datetime.utcnow()
        await db.commit()

    return delivery


async def mark_failed(db: AsyncSession, message_id, user_id):

    result = await db.execute(
        select(MessageDelivery)
        .where(MessageDelivery.message_id == message_id)
        .where(MessageDelivery.user_id == user_id)
    )

    delivery = result.scalar_one_or_none()

    if delivery:
        delivery.status = "failed"
        delivery.updated_at = datetime.utcnow()
        await db.commit()

    return delivery


async def get_delivery_status(db: AsyncSession, message_id):

    result = await db.execute(
        select(MessageDelivery)
        .where(MessageDelivery.message_id == message_id)
    )

    return result.scalars().all()