from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy import create_engine
from backend.app.config import settings

# Async engine for FastAPI endpoints
async_engine = create_async_engine(settings.DATABASE_URL, echo=False)
AsyncSessionLocal = async_sessionmaker(async_engine, class_=AsyncSession, expire_on_commit=False)

# Sync engine for seeding and agent tools
sync_engine = create_engine(settings.DATABASE_URL_SYNC, echo=False)


async def get_db() -> AsyncSession:
    async with AsyncSessionLocal() as session:
        yield session
