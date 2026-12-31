"""Acceso a datos de paquetes. Las relaciones se cargan siempre de forma explícita."""

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.catalogo import Paquete


async def listar(
    db: AsyncSession, *, evento_id: uuid.UUID, solo_activos: bool = False
) -> list[Paquete]:
    consulta = (
        select(Paquete)
        .options(selectinload(Paquete.beneficios))
        .where(Paquete.evento_id == evento_id)
        .order_by(Paquete.orden, Paquete.nombre)
    )
    if solo_activos:
        consulta = consulta.where(Paquete.activo.is_(True))
    return list((await db.scalars(consulta)).all())


async def buscar(db: AsyncSession, paquete_id: uuid.UUID) -> Paquete | None:
    return await db.scalar(
        select(Paquete).options(selectinload(Paquete.beneficios)).where(Paquete.id == paquete_id)
    )


async def buscar_por_nombre(
    db: AsyncSession, *, evento_id: uuid.UUID, nombre: str
) -> Paquete | None:
    return await db.scalar(
        select(Paquete).where(Paquete.evento_id == evento_id, Paquete.nombre == nombre.strip())
    )


async def tiene_ventas(db: AsyncSession, paquete_id: uuid.UUID) -> bool:
    """Con ventas no se elimina: se desactiva (docs/03 «Paquetes»)."""
    from app.models.operaciones import OperacionStand

    return (
        await db.scalar(
            select(OperacionStand.id).where(OperacionStand.paquete_id == paquete_id).limit(1)
        )
    ) is not None
