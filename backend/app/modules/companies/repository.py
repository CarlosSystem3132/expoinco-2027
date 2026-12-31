"""Acceso a datos de empresas, contactos y seguimiento (docs/04, RF-02, RF-19)."""

import uuid

from sqlalchemy import exists, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.empresas import Contacto, Empresa, Seguimiento
from app.models.enums import EstadoEmpresa, TipoSeguimiento


async def crear(db: AsyncSession, empresa: Empresa) -> Empresa:
    db.add(empresa)
    return empresa


async def buscar(db: AsyncSession, empresa_id: uuid.UUID) -> Empresa | None:
    return await db.scalar(
        select(Empresa).options(selectinload(Empresa.contactos)).where(Empresa.id == empresa_id)
    )


async def listar(
    db: AsyncSession,
    *,
    evento_id: uuid.UUID,
    propietario_id: uuid.UUID | None = None,
    estado: EstadoEmpresa | None = None,
    rubro_id: uuid.UUID | None = None,
    sin_asignar: bool = False,
    busqueda: str | None = None,
    limite: int = 100,
    desplazamiento: int = 0,
) -> list[Empresa]:
    consulta = (
        select(Empresa)
        .options(selectinload(Empresa.contactos))
        .where(Empresa.evento_id == evento_id)
        .order_by(Empresa.creado_en.desc())
    )
    if propietario_id is not None:
        consulta = consulta.where(Empresa.propietario_id == propietario_id)
    if estado is not None:
        consulta = consulta.where(Empresa.estado == estado)
    if rubro_id is not None:
        consulta = consulta.where(Empresa.rubro_id == rubro_id)
    if sin_asignar:
        consulta = consulta.where(Empresa.propietario_id.is_(None))
    if busqueda:
        patron = f"%{busqueda.strip().lower()}%"
        consulta = consulta.where(
            func.lower(Empresa.razon_social).like(patron)
            | func.lower(func.coalesce(Empresa.correo, "")).like(patron)
        )
    consulta = consulta.limit(min(limite, 500)).offset(max(desplazamiento, 0))
    return list((await db.scalars(consulta)).all())


async def tiene_seguimiento_visible(db: AsyncSession, empresa_id: uuid.UUID) -> bool:
    """«Nuevo» = sin seguimiento. Los registros ocultados por «Limpiar seguimiento» no cuentan."""
    return bool(
        await db.scalar(
            select(
                exists().where(Seguimiento.empresa_id == empresa_id, Seguimiento.oculto.is_(False))
            )
        )
    )


async def crear_contacto(db: AsyncSession, contacto: Contacto) -> Contacto:
    db.add(contacto)
    return contacto


async def registrar_seguimiento(db: AsyncSession, seguimiento: Seguimiento) -> Seguimiento:
    db.add(seguimiento)
    return seguimiento


async def listar_seguimiento(
    db: AsyncSession, *, empresa_id: uuid.UUID, incluir_ocultos: bool = False
) -> list[Seguimiento]:
    consulta = (
        select(Seguimiento)
        .where(Seguimiento.empresa_id == empresa_id)
        .order_by(Seguimiento.fecha.desc())
    )
    if not incluir_ocultos:
        consulta = consulta.where(Seguimiento.oculto.is_(False))
    return list((await db.scalars(consulta)).all())


async def ocultar_seguimiento(db: AsyncSession, *, empresa_id: uuid.UUID) -> int:
    """«Limpiar seguimiento» oculta los registros; no borra nada (docs/07)."""
    from typing import Any, cast

    from sqlalchemy import CursorResult, update

    resultado = await db.execute(
        update(Seguimiento)
        .where(Seguimiento.empresa_id == empresa_id, Seguimiento.oculto.is_(False))
        .values(oculto=True)
    )
    return cast(CursorResult[Any], resultado).rowcount or 0


async def ventas_de_empresa(db: AsyncSession, *, empresa_id: uuid.UUID):
    from app.models.operaciones import Operacion

    consulta = (
        select(Operacion)
        .options(selectinload(Operacion.stands))
        .where(Operacion.empresa_id == empresa_id)
        .order_by(Operacion.creado_en.desc())
    )
    return list((await db.scalars(consulta)).all())


async def contar_por_estado(db: AsyncSession, *, evento_id: uuid.UUID) -> dict[str, int]:
    filas = (
        await db.execute(
            select(Empresa.estado, func.count())
            .where(Empresa.evento_id == evento_id)
            .group_by(Empresa.estado)
        )
    ).all()
    return {estado.value: cuantas for estado, cuantas in filas}


TIPOS_SEGUIMIENTO = tuple(TipoSeguimiento)
