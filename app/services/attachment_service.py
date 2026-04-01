from sqlalchemy.ext.asyncio import AsyncSession

from app.models.attachment import Attachment


async def create_attachment(db: AsyncSession, message_id, data):

    attachment = Attachment(
        message_id=message_id,
        file_name=data.file_name,
        file_type=data.file_type,
        file_url=data.file_url
    )

    db.add(attachment)
    await db.commit()
    await db.refresh(attachment)

    return attachment