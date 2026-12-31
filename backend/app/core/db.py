"""Conexión asíncrona y sesión de base de datos. La API es la única que escribe (docs/06)."""

from collections.abc import AsyncGenerator

from sqlalchemy import MetaData
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from app.core.config import get_settings

# Nombres de restricciones estables: imprescindible para las migraciones de Alembic.
CONVENCION_NOMBRES = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=CONVENCION_NOMBRES)


_ajustes = get_settings()
engine = create_async_engine(_ajustes.database_url, pool_pre_ping=True, future=True)
SesionLocal = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with SesionLocal() as sesion:
        yield sesion


async def cerrar_motor() -> None:
    """Libera el pool al apagar la API."""
    await engine.dispose()
