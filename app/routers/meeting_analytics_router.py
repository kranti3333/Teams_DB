from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.db.session import get_db
from app.models.meeting_analytics import MeetingAnalytics
from app.core.dependencies import require_company_user
from app.core.meeting_permissions import ensure_meeting_host

router = APIRouter(prefix="/api/v1/meeting-analytics", tags=["Meeting Analytics"])


@router.get("/{meeting_id}")
async def meeting_analytics(
    meeting_id: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_company_user)
):

    await ensure_meeting_host(meeting_id, user, db)

    query = select(MeetingAnalytics).where(
        MeetingAnalytics.meeting_id == meeting_id
    )

    result = await db.execute(query)

    return result.scalars().all()