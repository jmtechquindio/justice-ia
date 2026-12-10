from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from app.core.config import settings


class Base(DeclarativeBase):
    """Base declarativa para modelos SQLAlchemy."""


engine = create_async_engine(settings.database_url, echo=False, future=True)
AsyncSessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Provee una sesión de base de datos asíncrona por petición."""
    async with AsyncSessionLocal() as session:
        yield session


async def init_db() -> None:
    """Inicializa tablas en DEV/Test cuando no se ejecuta Alembic."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
