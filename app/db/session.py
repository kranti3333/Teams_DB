from sqlalchemy.ext.asyncio import (
    create_async_engine,
    async_sessionmaker,
    AsyncSession
)

from app.core.config import settings


# =============================
# DATABASE ENGINE
# =============================

engine = create_async_engine(
    settings.DATABASE_URL,
    echo=False,               # set True only for debugging
    pool_pre_ping=True,
    pool_size=10,
    max_overflow=20
)


# =============================
# SESSION FACTORY
# =============================

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False
)


# =============================
# DATABASE DEPENDENCY
# =============================

async def get_db():

    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()