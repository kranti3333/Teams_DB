from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import jwt, JWTError
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.core.config import settings
from app.db.session import get_db
from app.models.user import User

security = HTTPBearer()


# =====================================================
#  NORMAL ACCESS TOKEN DEPENDENCY
# =====================================================
async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db=Depends(get_db),
):
    token = credentials.credentials

    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])

        if payload.get("type") != "access":
            raise HTTPException(status_code=401, detail="Invalid access token")

        user_id = payload.get("user_id")

    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")

    # IMPORTANT: Eager load company to avoid MissingGreenlet
    result = await db.execute(
        select(User)
        .options(selectinload(User.company))
        .where(User.id == user_id)
    )

    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(status_code=401, detail="User not found")

    return user


# =====================================================
#  MFA TEMP TOKEN DEPENDENCY
# =====================================================
async def get_mfa_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db=Depends(get_db),
):
    token = credentials.credentials

    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])

        if payload.get("type") != "mfa_temp":
            raise HTTPException(status_code=401, detail="Invalid MFA token")

        user_id = payload.get("user_id")

    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")

    result = await db.execute(
        select(User)
        .options(selectinload(User.company))
        .where(User.id == user_id)
    )

    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(status_code=401, detail="User not found")

    return user


# =====================================================
#  SUPER ADMIN DEPENDENCY
# =====================================================
async def get_super_admin(current_user: User = Depends(get_current_user)):
    if current_user.role != "SUPER_ADMIN":
        raise HTTPException(status_code=403, detail="Access denied")

    return current_user


async def require_company_admin(user):

    if user.role != "COMPANY_ADMIN":
        raise HTTPException(403, "Company admin access required")

    return user


async def require_team_admin(user):

    if user.role not in ["TEAM_ADMIN", "COMPANY_ADMIN"]:
        raise HTTPException(403, "Team admin access required")

    return user

async def require_company_user(user: User = Depends(get_current_user)):

    # block super admin from messaging module
    if user.role == "SUPER_ADMIN":
        raise HTTPException(403, "Super admin cannot access company messaging")

    return user

# =====================================================
# GENERIC ROLE CHECK
# =====================================================
def require_roles(roles: list[str]):
    async def role_checker(user: User = Depends(get_current_user)):

        if user.role not in roles:
            raise HTTPException(
                status_code=403,
                detail="You do not have permission to access this resource"
            )

        return user

    return role_checker