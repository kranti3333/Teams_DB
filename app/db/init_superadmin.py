import asyncio
from sqlalchemy import select

from app.db.session import AsyncSessionLocal
from app.models.user import User
from app.core.security import hash_password


async def create_super_admin():

    async with AsyncSessionLocal() as db:

        result = await db.execute(
            select(User).where(User.role == "SUPER_ADMIN")
        )

        existing = result.scalar_one_or_none()

        if existing:
            print("Super admin already exists")
            return

        super_admin = User(
            full_name="Super Admin",
            mobile_number="9999999999",
            email="superadmin@levitica.com",
            password_hash=hash_password("Admin@123"),
            role="SUPER_ADMIN",
            status="active",
            email_verified=True,
            is_active=True
        )

        db.add(super_admin)
        await db.commit()

        print("Super admin created successfully")


if __name__ == "__main__":
    asyncio.run(create_super_admin())