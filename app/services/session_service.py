from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from datetime import datetime
from app.models.session import Session
from app.core.security import create_refresh_token, hash_token


async def enforce_session_limit(user, request, db: AsyncSession):
    # Count active sessions
    result = await db.execute(
        select(func.count()).select_from(Session).where(
            Session.user_id == user.id,
            Session.is_active == True
        )
    )
    active_sessions = result.scalar()

    if user.company and active_sessions >= user.company.max_concurrent_sessions:
        # Remove oldest session
        oldest_result = await db.execute(
            select(Session)
            .where(Session.user_id == user.id, Session.is_active == True)
            .order_by(Session.expires_at.asc())
        )
        oldest_session = oldest_result.scalars().first()

        if oldest_session:
            oldest_session.is_active = False


async def create_user_session(user, request, db: AsyncSession):
    refresh_token = create_refresh_token()
    refresh_token_hash = hash_token(refresh_token)

    session = Session(
        user_id=user.id,
        refresh_token_hash=refresh_token_hash,
        device_id=request.headers.get("User-Agent"),
        ip_address=request.client.host,
        is_active=True,
    )

    db.add(session)
    await db.commit()

    return refresh_token

async def terminate_session(session_id, user, db: AsyncSession):
    result = await db.execute(
        select(Session).where(
            Session.id == session_id,
            Session.user_id == user.id
        )
    )
    session = result.scalar_one_or_none()

    if not session:
        raise Exception("Session not found")

    session.is_active = False
    await db.commit()