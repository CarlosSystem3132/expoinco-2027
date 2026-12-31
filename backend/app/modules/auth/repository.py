"""Acceso a datos de usuarios y sesiones."""

import uuid
from datetime import datetime
from typing import Any, cast

from sqlalchemy import CursorResult, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.usuarios import Sesion, Usuario


async def buscar_por_correo(db: AsyncSession, correo: str) -> Usuario | None:
    return await db.scalar(select(Usuario).where(Usuario.correo == correo.strip().lower()))


async def buscar_por_id(db: AsyncSession, usuario_id: uuid.UUID) -> Usuario | None:
    return await db.get(Usuario, usuario_id)


def crear_sesion(
    db: AsyncSession,
    *,
    usuario_id: uuid.UUID,
    hash_refresh: str,
    dispositivo: str | None,
    expira: datetime,
) -> Sesion:
    sesion = Sesion(
        usuario_id=usuario_id, hash_refresh=hash_refresh, dispositivo=dispositivo, expira=expira
    )
    db.add(sesion)
    return sesion


async def buscar_sesion(db: AsyncSession, hash_refresh: str) -> Sesion | None:
    return await db.scalar(select(Sesion).where(Sesion.hash_refresh == hash_refresh))


def revocar_sesion(db: AsyncSession, sesion: Sesion) -> None:
    sesion.revocada = True


async def revocar_todas(db: AsyncSession, usuario_id: uuid.UUID) -> int:
    resultado = await db.execute(
        update(Sesion)
        .where(Sesion.usuario_id == usuario_id, Sesion.revocada.is_(False))
        .values(revocada=True)
    )
    return cast(CursorResult[Any], resultado).rowcount or 0
