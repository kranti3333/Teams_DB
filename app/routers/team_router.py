from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.session import get_db
from app.models.team import Team
from app.core.dependencies import get_current_user
from app.models.user import User

router = APIRouter(prefix="/teams", tags=["Teams"])

# ==============================================
# Company Admin Creates Team
# ==============================================
@router.post("/")
async def create_team(
    name: str,
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if current_user.role != "COMPANY_ADMIN":
        raise HTTPException(403, "Only Company Admin can create teams")

    team = Team(
        name=name,
        company_id=current_user.company_id,
    )

    db.add(team)
    await db.commit()

    return {
        "message": "Team created successfully",
        "team_id": str(team.id)
        }
# ======================================================
# Company Admin Assign Team Lead
# ======================================================
@router.post("/{team_id}/assign-lead")
async def assign_team_lead(
    team_id: str,
    user_id: str,
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if current_user.role != "COMPANY_ADMIN":
        raise HTTPException(403, "Access denied")

    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(404, "User not found")

    user.role = "TEAM_ADMIN"
    user.team_id = team_id

    await db.commit()

    return {"message": "User promoted to Team Admin"}