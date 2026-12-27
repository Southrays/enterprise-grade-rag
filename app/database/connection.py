from collections.abc import AsyncGenerator

from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.config import settings

# Get the database URL from our environment configuration
database_url = make_url(settings.supabase_db_url.get_secret_value())


# Convert the standard PostgreSQL URL to SQLAlchemy's asyncpg format
if database_url.drivername in {"postgres", "postgresql"}:
    database_url = database_url.set(
        drivername="postgresql+asyncpg"
    )


# Create the database engine
engine = create_async_engine(
    database_url,
    echo=False,
    pool_pre_ping=True,
    pool_size=5,
    max_overflow=5,
    connect_args={"ssl": "require"},
)


# Create a factory for database sessions
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


# FastAPI dependency for obtaining a database session
async def get_db() -> AsyncGenerator[AsyncSession]:
    async with AsyncSessionLocal() as session:
        yield session