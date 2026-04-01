from datetime import datetime
import secrets
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.security import hash_password
from app.db.session import get_db
from app.models.company import Company
from app.core.dependencies import get_super_admin
from app.models.invite import InviteToken
from app.models.user import User


router = APIRouter(prefix="/superadmin", tags=["Super Admin"])


@router.post("/create-company")
async def create_company(
    name: str,
    domain: str,
    db: AsyncSession = Depends(get_db),
    super_admin=Depends(get_super_admin)
):
    existing = await db.execute(select(Company).where(Company.domain == domain))
    if existing.scalar_one_or_none():
        return {"error": "Company already exists"}

    company = Company(
        name=name,
        domain=domain,
        is_verified=False,
        is_active=True
    )

    db.add(company)
    await db.commit()

    return {
        "message": "Company created successfully",
        "company_id": str(company.id),
        "domain": company.domain
    }

@router.post("/invite-company-admin")
async def invite_company_admin(
    company_id: str,
    email: str,
    db: AsyncSession = Depends(get_db),
    super_admin=Depends(get_super_admin)
):
    result = await db.execute(select(Company).where(Company.id == company_id))
    company = result.scalar_one_or_none()

    if not company:
        raise HTTPException(404, "Company not found")

    token = secrets.token_urlsafe(32)

    invite = InviteToken(
        email=email,
        token=token,
        company_id=company.id
    )

    db.add(invite)
    await db.commit()

    # TODO: Send email via SendGrid
    invite_link = f"https://yourapp.com/auth/activate?token={token}"

    return {
        "message": "Invite sent successfully",
        "activation_link": invite_link
    }

# ======================================================
# COMPANY ADMIN ACTIVATION
# ======================================================
@router.post("/activate")
async def activate_company_admin(
    token: str,
    password: str,
    full_name: str,
    mobile_number: str,
    db: AsyncSession = Depends(get_db)
):

    result = await db.execute(
        select(InviteToken).where(InviteToken.token == token)
    )

    invite = result.scalar_one_or_none()

    if not invite:
        raise HTTPException(400, "Invalid token")

    if invite.is_used:
        raise HTTPException(400, "Token already used")

    user = User(
        full_name=full_name,
        mobile_number=mobile_number,
        email=invite.email,
        password_hash=hash_password(password),
        role="COMPANY_ADMIN",
        company_id=invite.company_id,
        status="active",
        is_active=True
    )

    db.add(user)

    invite.is_used = True

    await db.commit()

    return {
        "message": "Company admin activated successfully",
        "user_id": str(user.id),
        "company_id": str(user.company_id)
    }



@router.get("/companies")
async def list_companies(
    db: AsyncSession = Depends(get_db),
    super_admin=Depends(get_super_admin)
):
    result = await db.execute(select(Company))
    companies = result.scalars().all()

    return companies