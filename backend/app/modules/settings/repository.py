"""Acceso a datos de evento y configuración."""

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.evento import Configuracion, Evento, Rubro


async def evento_activo(db: AsyncSession) -> Evento | None:
    return await db.scalar(select(Evento).where(Evento.activo.is_(True)).limit(1))


async def listar_eventos(db: AsyncSession) -> list[Evento]:
    return list((await db.scalars(select(Evento).order_by(Evento.fecha_inicio.desc()))).all())


async def buscar_configuracion(db: AsyncSession, clave: str) -> Configuracion | None:
    return await db.scalar(select(Configuracion).where(Configuracion.clave == clave))


async def listar_configuracion(db: AsyncSession) -> list[Configuracion]:
    return list((await db.scalars(select(Configuracion).order_by(Configuracion.clave))).all())


async def listar_rubros(db: AsyncSession, *, solo_activos: bool = True) -> list[Rubro]:
    consulta = select(Rubro).order_by(Rubro.orden, Rubro.nombre)
    if solo_activos:
        consulta = consulta.where(Rubro.activo.is_(True))
    return list((await db.scalars(consulta)).all())


async def buscar_rubro(db: AsyncSession, rubro_id: uuid.UUID) -> Rubro | None:
    return await db.get(Rubro, rubro_id)


async def buscar_rubro_por_nombre(db: AsyncSession, nombre: str) -> Rubro | None:
    return await db.scalar(select(Rubro).where(Rubro.nombre == nombre.strip()))
