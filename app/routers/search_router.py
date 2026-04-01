from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.core.dependencies import require_roles

from app.schemas.search_schema import SearchQuery

from app.services.search_service import (
    search_messages,
    search_channels
)

router = APIRouter(prefix="/api/v1/search", tags=["Search"])


# ----------------------------------------------------
# SEARCH MESSAGES
# ----------------------------------------------------
@router.post("/messages")
async def search_messages_endpoint(
    data: SearchQuery,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_roles(["USER","TEAM_ADMIN","COMPANY_ADMIN"]))
):

    messages = await search_messages(
        db,
        data.query,
        user,
        data.limit,
        data.offset
    )

    return messages


# ----------------------------------------------------
# SEARCH CHANNELS
# ----------------------------------------------------
@router.post("/channels")
async def search_channels_endpoint(
    data: SearchQuery,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_roles(["USER","TEAM_ADMIN","COMPANY_ADMIN"]))
):

    channels = await search_channels(
        db,
        data.query,
        user,
        data.limit,
        data.offset
    )

    return channels