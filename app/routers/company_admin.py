import dns.resolver
import secrets
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import company
from app.models.company import Company
from app.db.session import get_db
from app.core.dependencies import get_current_user
from app.models.user import User
import pandas as pd
from fastapi import UploadFile, File
from app.models.invite import InviteToken
from app.services.email_service import send_email
from app.core.config import settings
from app.services.email_service import send_email, render_template

router = APIRouter(prefix="/company", tags=["Company Admin"])

# ======================================================
# 1️⃣ DOMAIN VERIFICATION
# ======================================================
@router.post("/generate-domain-verification")
async def generate_verification_token(
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    if current_user.role != "COMPANY_ADMIN":
        raise HTTPException(403, "Access denied")

    result = await db.execute(
        select(Company).where(Company.id == current_user.company_id)
    )
    company = result.scalar_one_or_none()

    if not company:
        raise HTTPException(404, "Company not found")

    token = secrets.token_urlsafe(16)
    company.verification_token = token

    await db.commit()

    return {
        "dns_record": f"levitica-verification={token}",
        "type": "TXT",
    }

# ===============================================
# 2️⃣ Verify domain
# ===============================================
@router.post("/verify-domain")
async def verify_domain(
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    if current_user.role != "COMPANY_ADMIN":
        raise HTTPException(403, "Access denied")

    # ✅ Explicit query instead of lazy load
    result = await db.execute(
        select(Company).where(Company.id == current_user.company_id)
    )
    company = result.scalar_one_or_none()

    if not company:
        raise HTTPException(404, "Company not found")

    try:
        answers = dns.resolver.resolve(company.domain, "TXT")
        for rdata in answers:
            if company.verification_token in str(rdata):
                company.is_verified = True
                await db.commit()
                return {"message": "Domain verified successfully"}

    except Exception:
        pass

    raise HTTPException(400, "Verification failed")


@router.post("/verify-domain1")
async def verify_domain1(
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),):

    company.is_verified = True
    await db.commit()
    return {"message": "Domain verified (dev mode)"}

# =========================================================
# Admin Views Pending Users
# =========================================================
@router.get("/users/pending")
async def get_pending_users(
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if current_user.role != "COMPANY_ADMIN":
        raise HTTPException(403, "Access denied")

    result = await db.execute(
        select(User).where(
            User.company_id == current_user.company_id,
            User.status == "pending"
        )
    )

    users = result.scalars().all()

    return users

# ==========================================================
# Company Admin Approves User
# ==========================================================
@router.post("/users/{user_id}/approve")
async def approve_user(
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

    user.status = "active"
    user.is_active = True

    await db.commit()

    # -----------------------------------
    # Render email template
    # -----------------------------------

    html_body = render_template(
        "user_approved.html",
        {
            "full_name": user.full_name,
            "login_link": "http://localhost:3000/login"
        }
    )

    await send_email(
        user.email,
        "Your account has been approved",
        html_body
    )

    return {
        "message": "User approved and email sent"
    }


# ============================================
# Admin Reject Users
# ============================================
@router.post("/users/{user_id}/reject")
async def reject_user(
    user_id: str,
    reason: str | None = None,
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):

    if current_user.role != "COMPANY_ADMIN":
        raise HTTPException(403, "Access denied")

    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(404, "User not found")

    if user.status != "pending":
        raise HTTPException(400, "User already processed")

    user.status = "rejected"
    user.rejection_reason = reason
    user.is_active = False

    await db.commit()

    # -----------------------------------
    # Render rejection email
    # -----------------------------------

    html_body = render_template(
        "user_rejected.html",
        {
            "full_name": user.full_name,
            "reason": reason,
        }
    )

    await send_email(
        user.email,
        "Registration Rejected",
        html_body
    )

    return {
        "message": "User rejected and email sent",
        "user_id": str(user.id)
    }

# ==========================================
# users Bulk import by Admin """Format email,role,team"
# =========================================
@router.post("/users/import")
async def bulk_import_users(
    file: UploadFile = File(...),
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):

    if current_user.role != "COMPANY_ADMIN":
        raise HTTPException(403, "Access denied")

    df = pd.read_csv(file.file)

    created = []

    for _, row in df.iterrows():

        user = User(
            email=row["email"],
            role=row["role"],
            company_id=current_user.company_id,
            status="active",
        )

        db.add(user)
        created.append(row["email"])

    await db.commit()

    return {
        "message": "Users imported successfully",
        "created_users": created
    }

# =================================================
# INVITE USER VIA EMAIL FLOW
# =================================================

@router.post("/users/invite")
async def invite_user(
    email: str,
    role: str,
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):

    if current_user.role not in ["COMPANY_ADMIN", "TEAM_ADMIN"]:
        raise HTTPException(403, "Access denied")
    
    if role not in ["USER", "CLIENT", "GUEST"]:
        raise HTTPException(400, "Invalid role")

    token = secrets.token_urlsafe(32)

    invite = InviteToken(
        email=email,
        token=token,
        company_id=current_user.company_id,
        role=role
    )

    db.add(invite)
    await db.commit()

    #invite_link = f"{settings.FRONTEND_URL}/activate?token={token}"
    activation_link = f"http://localhost:3000/activate?token={token}"


    html = f"""
    <h2>Levitica Invitation</h2>
    <p>You have been invited to join your company workspace.</p>
    <a href="{activation_link}">Activate Account</a>
    """

    await send_email(
        email,
        "You are invited to Levitica",
        html
    )

    return {
        "message": "Invitation sent successfully",
        "activation_link": activation_link,
        "role": role
    }