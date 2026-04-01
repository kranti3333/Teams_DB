from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.schemas.bookmark_schema import BookmarkCreate
from app.core.dependencies import require_roles

from app.services.bookmark_service import (
    create_bookmark,
    list_bookmarks,
    get_bookmark,
    update_bookmark,
    delete_bookmark
)

router = APIRouter(prefix="/api/v1/bookmarks", tags=["Bookmarks"])


# ----------------------------------------------------
# CREATE BOOKMARK
# ----------------------------------------------------
@router.post("")
async def create_bookmark_endpoint(
    data: BookmarkCreate,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_roles(["USER","TEAM_ADMIN","COMPANY_ADMIN"]))
):

    bookmark = await create_bookmark(db, data.message_id, user)

    if not bookmark:
        raise HTTPException(400, "Bookmark already exists")

    return bookmark


# ----------------------------------------------------
# LIST BOOKMARKS
# ----------------------------------------------------
@router.get("")
async def list_bookmarks_endpoint(
    db: AsyncSession = Depends(get_db),
    user=Depends(require_roles(["USER","TEAM_ADMIN","COMPANY_ADMIN"]))
):

    return await list_bookmarks(db, user)


# ----------------------------------------------------
# GET BOOKMARK
# ----------------------------------------------------
@router.get("/{bookmark_id}")
async def get_bookmark_endpoint(
    bookmark_id: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_roles(["USER","TEAM_ADMIN","COMPANY_ADMIN"]))
):

    try:
        return await get_bookmark(db, bookmark_id, user)
    except Exception as e:
        raise HTTPException(404, str(e))


# ----------------------------------------------------
# UPDATE BOOKMARK
# ----------------------------------------------------
@router.put("/{bookmark_id}")
async def update_bookmark_endpoint(
    bookmark_id: str,
    data: BookmarkCreate,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_roles(["USER","TEAM_ADMIN","COMPANY_ADMIN"]))
):

    try:
        return await update_bookmark(
            db,
            bookmark_id,
            data.message_id,
            user
        )
    except Exception as e:
        raise HTTPException(400, str(e))


# ----------------------------------------------------
# DELETE BOOKMARK
# ----------------------------------------------------
@router.delete("/{bookmark_id}")
async def delete_bookmark_endpoint(
    bookmark_id: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_roles(["USER","TEAM_ADMIN","COMPANY_ADMIN"]))
):

    try:
        await delete_bookmark(db, bookmark_id, user)
    except Exception as e:
        raise HTTPException(404, str(e))

    return {"message": "bookmark deleted"}