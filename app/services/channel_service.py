from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime

#from app.models import user
from app.models.channel import Channel
from app.models.channel_member import ChannelMember


async def create_channel(db: AsyncSession, data, user):

    channel = Channel(
        name=data.name,
        slug=data.slug,
        type=data.type or "public",
        is_private=data.is_private,
        description=data.description,
        company_id=user.company_id,
        team_id=data.team_id,
        created_by=user.id,
        avatar_url=data.avatar_url,
        banner_url=data.banner_url,
        topic=data.topic,
        purpose=data.purpose,
        parent_channel_id=data.parent_channel_id,
        is_discoverable=data.is_discoverable,
        message_retention_days=data.message_retention_days,
        max_members=data.max_members,
        default_access=data.default_access,
        settings=data.settings.dict() if data.settings else {},
        moderation_settings=data.moderation_settings,
    )

    db.add(channel)
    await db.commit()
    await db.refresh(channel)

    member = ChannelMember(
        channel_id=channel.id,
        user_id=user.id,
        role="owner"
    )

    db.add(member)
    await db.commit()

    return channel


async def get_channel(db: AsyncSession, channel_id, company_id):

    result = await db.execute(
        select(Channel).where(
            Channel.id == channel_id,
            Channel.company_id == company_id
        )
    )

    return result.scalar_one_or_none()


async def get_channel_by_slug(db: AsyncSession, slug, user):

    result = await db.execute(
        select(Channel).where(
            Channel.slug == slug,
            Channel.company_id == user.company_id
        )
    )

    return result.scalar_one_or_none()


async def list_channels(db: AsyncSession, user):

    result = await db.execute(
        select(Channel)
        .outerjoin(ChannelMember, ChannelMember.channel_id == Channel.id)
        .where(
            Channel.company_id == user.company_id,
        )
        .where(
            (Channel.is_private == False) |
            (ChannelMember.user_id == user.id)
        )
    )

    return result.scalars().unique().all()

async def update_channel(db: AsyncSession, channel, data):

    for key, value in data.dict(exclude_unset=True).items():
        setattr(channel, key, value)

    channel.updated_at = datetime.utcnow()

    await db.commit()
    await db.refresh(channel)

    return channel


async def archive_channel(db: AsyncSession, channel):

    channel.is_archived = True
    channel.archived_at = datetime.utcnow()
    channel.updated_at = datetime.utcnow()

    await db.commit()
    await db.refresh(channel)

    return channel


async def unarchive_channel(db: AsyncSession, channel):

    channel.is_archived = False
    channel.archived_at = None
    channel.updated_at = datetime.utcnow()

    await db.commit()
    await db.refresh(channel)

    return channel