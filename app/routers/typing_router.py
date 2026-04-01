from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db

from app.core.dependencies import require_roles

from app.services.typing_service import (
    start_typing,
    stop_typing
)

router = APIRouter(prefix="/api/v1/channels", tags=["Typing Indicator"])


# ----------------------------------------------------
# START TYPING
# ----------------------------------------------------
@router.post("/{channel_id}/typing/start")
async def start_typing_endpoint(
    channel_id: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_roles(["USER","TEAM_ADMIN","COMPANY_ADMIN"]))
):

    try:
        response = await start_typing(db, channel_id, user)
    except Exception as e:
        raise HTTPException(403, str(e))

    return response


# ----------------------------------------------------
# STOP TYPING
# ----------------------------------------------------
@router.post("/{channel_id}/typing/stop")
async def stop_typing_endpoint(
    channel_id: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_roles(["USER","TEAM_ADMIN","COMPANY_ADMIN"]))
):

    try:
        response = await stop_typing(db, channel_id, user)
    except Exception as e:
        raise HTTPException(403, str(e))

    return response