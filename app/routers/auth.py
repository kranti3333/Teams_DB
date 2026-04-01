import secrets

import pyotp
import base64
import qrcode
import httpx
from jose import jwt
import requests
from io import BytesIO
from datetime import datetime
#from app.models import user
from app.schemas.auth import RegisterSchema
from fastapi.responses import RedirectResponse
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload
from app.services.email_service import send_email
from app.models.password_reset import PasswordResetToken

from app.db.session import get_db
from app.models.company import Company
from app.models.invite import InviteToken
from app.models.user import User
from app.models.session import Session
from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
    create_refresh_token,
    hash_token,
    create_mfa_temp_token
)
from app.core.dependencies import get_current_user, get_mfa_user
from app.services.session_service import terminate_session
from app.services.email_service import send_email, render_template

router = APIRouter(prefix="/auth", tags=["Auth"])

# =====================================================
# User Self register
# =====================================================
@router.post("/register")
async def register_user(
    data: RegisterSchema,
    db: AsyncSession = Depends(get_db)
):

    if data.password != data.confirm_password:
        raise HTTPException(400, "Passwords do not match")

    domain = data.email.split("@")[1]

    result = await db.execute(
        select(Company).where(Company.domain == domain)
    )

    company = result.scalar_one_or_none()

    if not company:
        raise HTTPException(404, "Company not found")

    # Check if user already exists
    result = await db.execute(
        select(User).where(User.email == data.email)
    )

    existing = result.scalar_one_or_none()

    if existing:
        raise HTTPException(400, "User already exists")

    user = User(
        full_name=data.full_name,
        email=data.email,
        mobile_number=data.mobile_number,
        password_hash=hash_password(data.password),
        company_id=company.id,
        role="USER",
        status="pending"
    )

    db.add(user)
    await db.commit()
    await db.refresh(user)

    return {
        "message": "Registration submitted for admin approval",
        "user_id": str(user.id),
        "status": "pending"
    }

# ======================================================
# User Accept invitation
# ======================================================
@router.post("/invite/accept")
async def accept_invite(
    token: str,
    full_name: str,
    mobile_number: str,
    password: str,
    db: AsyncSession = Depends(get_db)
):

    result = await db.execute(
        select(InviteToken).where(InviteToken.token == token)
    )

    invite = result.scalar_one_or_none()

    if not invite:
        raise HTTPException(400, "Invalid invite")

    if invite.is_used:
        raise HTTPException(400, "Invite already used")
    user = User(
        full_name=full_name,
        mobile_number=mobile_number,
        email=invite.email,
        password_hash=hash_password(password),
        role=invite.role,
        company_id=invite.company_id,
        status="active",
        is_active=True
    )

    db.add(user)
    invite.is_used = True

    await db.commit()

    return {
        "message": "Account activated successfully",
        "user_id": str(user.id),
        "company_id": str(user.company_id),
        "role": invite.role
    }

# ======================================================
#  LOGIN
# ======================================================
@router.post("/login", summary="User Login", description="""
Login with email and password.
             
Super Admin Test Credentials:
             
Email: superadmin@levitica.com  
Password: Admin@123
"""
)

async def login(
    email: str,
    password: str,
    request: Request,
    db: AsyncSession = Depends(get_db),
):

    result = await db.execute(
        select(User)
        .options(selectinload(User.company))
        .where(User.email == email)
    )
    user = result.scalar_one_or_none()

    if not user or not verify_password(password, user.password_hash):
        raise HTTPException(401, "Invalid credentials")

    if not user.is_active:
        raise HTTPException(403, "User inactive")

    if user.role == "USER" and user.status != "active":
        raise HTTPException(403, "Account awaiting admin approval")

    if user.status == "rejected":
        raise HTTPException(
            403,
            "Your registration was rejected by the administrator"
        )

    device_id = request.headers.get("User-Agent")

    # --------------------------------------------------
    # Check if device already trusted
    # --------------------------------------------------
    result = await db.execute(
        select(Session).where(
            Session.user_id == user.id,
            Session.device_id == device_id,
            Session.is_active == True,
            Session.is_trusted == True
        )
    )

    trusted_session = result.scalars().first()

    if trusted_session:
        return await issue_tokens(user, request, db, trusted=True)

    # --------------------------------------------------
    # SUPER ADMIN DOES NOT REQUIRE MFA
    # --------------------------------------------------
    if user.role != "SUPER_ADMIN":

        if user.company and user.company.mfa_required and not user.mfa_enabled:
            temp_token = create_mfa_temp_token(str(user.id))
            return {
                "mfa_setup_required": True,
                "mfa_token": temp_token,
                "user_role": user.role
            }

        if user.mfa_enabled:
            temp_token = create_mfa_temp_token(str(user.id))
            return {
                "mfa_required": True,
                "user_id": str(user.id),
                "mfa_token": temp_token,
                "user_role": user.role
            }

    return await issue_tokens(user, request, db)

# ======================================================
#  ISSUE TOKENS (Reusable Function)
# ======================================================
async def issue_tokens(user: User, request: Request, db: AsyncSession, trusted=False):

    # Count active sessions
    result = await db.execute(
        select(func.count(Session.id)).where(
            Session.user_id == user.id,
            Session.is_active == True,
        )
    )
    active_sessions = result.scalar()

    max_allowed = 3
    if user.company and user.company.max_sessions:
        max_allowed = user.company.max_sessions

    # if active_sessions >= max_allowed:
    #     raise HTTPException(
    #         status_code=403,
    #         detail="Maximum concurrent sessions reached"
    #     )
    if active_sessions >= max_allowed:

        result = await db.execute(
            select(Session)
            .where(Session.user_id == user.id, Session.is_active == True)
            .order_by(Session.created_at.asc())
            .limit(1)
        )

        oldest_session = result.scalar_one_or_none()

        if oldest_session:
            oldest_session.is_active = False
        # oldest_session = result.scalar_one()

        # oldest_session.is_active = False

    device_id = request.headers.get("User-Agent")

    access_token = create_access_token(
        {
            "user_id": str(user.id),
            "role": user.role,
            "company_id": str(user.company_id),
        }
    )

    refresh_token = create_refresh_token()
    refresh_token_hash = hash_token(refresh_token)

    session = Session(
        user_id=user.id,
        refresh_token_hash=refresh_token_hash,
        device_id=device_id,
        #device_id=request.headers.get("User-Agent"),
        ip_address=request.client.host,
        is_active=True,
        is_trusted=trusted,
    )

    db.add(session)
    await db.commit()

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "expires_in": 900,
        "user_role": user.role
    }

# ======================================================
#  MFA SETUP
# ======================================================
@router.post("/mfa/setup")
async def setup_mfa(
    current_user=Depends(get_mfa_user),
    db: AsyncSession = Depends(get_db),
):
    
    if current_user.role == "SUPER_ADMIN":
        raise HTTPException(403, "Super Admin does not use MFA")

    if current_user.mfa_enabled:
        raise HTTPException(400, "MFA already enabled")

    secret = pyotp.random_base32()
    current_user.mfa_secret = secret

    provisioning_uri = pyotp.TOTP(secret).provisioning_uri(
        name=current_user.email,
        issuer_name="Levitica"
    )

    qr = qrcode.make(provisioning_uri)
    buffer = BytesIO()
    qr.save(buffer, format="PNG")
    qr_base64 = base64.b64encode(buffer.getvalue()).decode()

    await db.commit()

    return {
        "secret": secret,
        "qr_code_base64": qr_base64,
    }


# ======================================================
#  MFA VERIFY (ENABLE MFA)
# ======================================================
@router.post("/mfa/verify")
async def verify_mfa(
    otp: str,
    current_user: User = Depends(get_mfa_user),
    db: AsyncSession = Depends(get_db),
):

    # Super Admin bypass rule
    if current_user.role == "SUPER_ADMIN":
        raise HTTPException(status_code=403, detail="Super Admin does not use MFA")

    # Check if MFA secret exists
    if not current_user.mfa_secret:
        raise HTTPException(status_code=400, detail="MFA not setup")

    totp = pyotp.TOTP(current_user.mfa_secret)

    # Validate OTP
    if not totp.verify(otp):
        raise HTTPException(status_code=400, detail="Invalid OTP")

    # Enable MFA
    current_user.mfa_enabled = True
    current_user.updated_at = datetime.utcnow()

    await db.commit()
    await db.refresh(current_user)

    return {
        "message": "MFA enabled successfully",
        "user_id": str(current_user.id),
        "email": current_user.email,
        "user_role": current_user.role,
        "mfa_enabled": current_user.mfa_enabled
    }

# ======================================================
#  LOGIN WITH MFA
# ======================================================
@router.post("/login/mfa")
async def login_with_mfa(
    user_id: str,
    otp: str,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(User).options(selectinload(User.company)).where(User.id == user_id))
    user = result.scalar_one_or_none()

    if not user or not user.mfa_enabled:
        raise HTTPException(400, "Invalid user")
    
    if user.status == "rejected":
        raise HTTPException(
            403,
            "Your registration was rejected by the administrator"
        )

    totp = pyotp.TOTP(user.mfa_secret)

    if not totp.verify(otp):
        raise HTTPException(401, "Invalid OTP")

    device_id = request.headers.get("User-Agent")

    # Trust this device
    result = await db.execute(
        select(Session).where(
            Session.user_id == user.id,
            Session.device_id == device_id
        )
    )

    session = result.scalar_one_or_none()

    if session:
        session.is_trusted = True

    await db.commit()

    return await issue_tokens(user, request, db, trusted=True)


# ======================================================
#  REFRESH TOKEN (ROTATION)
# ======================================================
@router.post("/refresh-token")
async def refresh_token(
    refresh_token: str,
    db: AsyncSession = Depends(get_db),
):
    refresh_token_hash = hash_token(refresh_token)

    result = await db.execute(
        select(Session).where(Session.refresh_token_hash == refresh_token_hash)
    )
    session = result.scalar_one_or_none()

    if not session or not session.is_active:
        raise HTTPException(401, "Invalid refresh token")

    if session.expires_at < datetime.utcnow():
        raise HTTPException(401, "Refresh token expired")

    new_refresh_token = create_refresh_token()
    session.refresh_token_hash = hash_token(new_refresh_token)

    result = await db.execute(
        select(User)
        .options(selectinload(User.company))
        .where(User.id == session.user_id)
    )
    user = result.scalar_one()

    new_access_token = create_access_token(
        {
            "user_id": str(user.id),
            "role": user.role,
            "company_id": str(user.company_id),
        }
    )

    await db.commit()

    return {
        "access_token": new_access_token,
        "refresh_token": new_refresh_token,
        "expires_in": 900,
    }


# ======================================================
#  LOGOUT
# ======================================================
@router.post("/logout")
async def logout(
    refresh_token: str,
    db: AsyncSession = Depends(get_db),
):
    refresh_token_hash = hash_token(refresh_token)

    result = await db.execute(
        select(Session).where(Session.refresh_token_hash == refresh_token_hash)
    )
    session = result.scalar_one_or_none()

    if not session:
        raise HTTPException(400, "Invalid token")

    session.is_active = False
    await db.commit()

    return {"message": "Logged out successfully"}

# ==============================================
# Forgot Password
# ==============================================
@router.post("/forgot-password")
async def forgot_password(
    email: str,
    db: AsyncSession = Depends(get_db)
):

    result = await db.execute(select(User).where(User.email == email))
    user = result.scalar_one_or_none()

    if not user:
        return {"message": "If email exists, reset link will be sent"}

    token = secrets.token_urlsafe(32)

    reset = PasswordResetToken(
        user_id=user.id,
        token=token
    )

    db.add(reset)
    await db.commit()

    reset_link = f"http://localhost:3000/reset-password?token={token}"

    html = f"""
    <h3>Password Reset</h3>
    <p>Click below to reset password</p>
    <a href="{reset_link}">Reset Password</a>
    """

    await send_email(
        user.email,
        "Reset your password",
        html
    )

    return {
        "message": "Password reset link sent"
    }

# ================================================
# Reset Password
# ================================================
@router.post("/reset-password")
async def reset_password(
    token: str,
    new_password: str,
    confirm_password: str,
    db: AsyncSession = Depends(get_db)
):

    if new_password != confirm_password:
        raise HTTPException(400, "Passwords do not match")

    result = await db.execute(
        select(PasswordResetToken).where(
            PasswordResetToken.token == token
        )
    )

    reset = result.scalar_one_or_none()

    if not reset:
        raise HTTPException(400, "Invalid token")

    if reset.is_used:
        raise HTTPException(400, "Token already used")

    if reset.expires_at < datetime.utcnow():
        raise HTTPException(400, "Token expired")

    result = await db.execute(select(User).where(User.id == reset.user_id))
    user = result.scalar_one()

    user.password_hash = hash_password(new_password)

    reset.is_used = True

    await db.commit()

    return {
        "message": "Password updated successfully"
    }

# ================================================
# Biometric Enable
# ================================================
@router.post("/enable-biometric")
async def enable_biometric(
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):

    current_user.biometric_enabled = True

    await db.commit()

    return {
        "message": "Biometric login enabled"
    }
# ================================================
# Biometric Login
# ================================================
@router.post("/biometric-login")
async def biometric_login(
    refresh_token: str,
    db: AsyncSession = Depends(get_db)
):

    token_hash = hash_token(refresh_token)

    result = await db.execute(
        select(Session).where(
            Session.refresh_token_hash == token_hash,
            Session.is_active == True
        )
    )

    session = result.scalar_one_or_none()

    if not session:
        raise HTTPException(401, "Invalid session")

    result = await db.execute(select(User).where(User.id == session.user_id))
    user = result.scalar_one()

    access_token = create_access_token({
        "user_id": str(user.id),
        "role": user.role,
        "company_id": str(user.company_id)
    })

    return {
        "access_token": access_token,
        "user_role": user.role
    }
# =================================================
# SSO INITIATE
# =================================================
@router.get("/sso/initiate")
async def sso_initiate(
    company_id: str,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(User.company).where(User.company_id == company_id))
    
    result = await db.execute(select(Company).where(Company.id == company_id))
    company = result.scalar_one_or_none()

    if not company or not company.sso_enabled:
        raise HTTPException(400, "SSO not enabled for this company")

    authorize_url = (
        f"{company.sso_authorize_url}"
        f"?client_id={company.sso_client_id}"
        f"&response_type=code"
        f"&redirect_uri={company.sso_redirect_uri}"
        f"&scope=openid email profile"
    )

    return RedirectResponse(authorize_url)

# ======================================================
# SSO CALLBACK
# ======================================================
@router.get("/sso/callback")
async def sso_callback(
    code: str,
    company_id: str,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Company).where(Company.id == company_id))
    company = result.scalar_one_or_none()

    if not company:
        raise HTTPException(400, "Invalid company")

    # Exchange code for token
    async with httpx.AsyncClient() as client:
        token_response = await client.post(
            company.sso_token_url,
            data={
                "client_id": company.sso_client_id,
                "client_secret": company.sso_client_secret,
                "code": code,
                "redirect_uri": company.sso_redirect_uri,
                "grant_type": "authorization_code",
            },
        )

    token_json = token_response.json()
    id_token = token_json.get("id_token")

    if not id_token:
        raise HTTPException(400, "Invalid SSO response")

    # Decode ID token
    payload = jwt.decode(
        id_token,
        options={"verify_signature": False},  # Simplified for now
    )

    email = payload.get("email")

    if not email:
        raise HTTPException(400, "Email not provided by SSO")

    # Check if user exists
    result = await db.execute(select(User).where(User.email == email))
    user = result.scalar_one_or_none()

    if not user:
        user = User(
            email=email,
            role="USER",
            company_id=company.id,
            is_active=True,
        )
        db.add(user)
        await db.commit()

    return await issue_tokens(user, request, db)

# ======================================================
#  GET ACTIVE SESSIONS
# ======================================================
@router.get("/sessions")
async def get_sessions(
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Session).where(
            Session.user_id == current_user.id,
            Session.is_active == True,
        )
    )

    sessions = result.scalars().all()
    return sessions


@router.delete("/sessions/{session_id}")
async def terminate_session(
    session_id: str,
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Session).where(
            Session.id == session_id,
            Session.user_id == current_user.id
        )
    )
    session = result.scalar_one_or_none()

    if not session:
        raise HTTPException(404, "Session not found")

    session.is_active = False
    await db.commit()

    return {"message": "Session terminated successfully"}

@router.post("/sessions/{session_id}/trust")
async def trust_device(
    session_id: str,
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Session).where(
            Session.id == session_id,
            Session.user_id == current_user.id
        )
    )
    session = result.scalar_one_or_none()

    if not session:
        raise HTTPException(404, "Session not found")

    session.is_trusted = True
    await db.commit()

    return {"message": "Device marked as trusted"}