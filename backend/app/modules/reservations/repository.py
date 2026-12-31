"""Acceso a datos de operaciones y retenciones."""

import uuid
from datetime import datetime
from typing import Any, cast

from sqlalchemy import CursorResult, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.enums import FaseOperacion
from app.models.operaciones import Operacion, OperacionStand, Retencion


async def generar_codigo(db: AsyncSession, prefijo: str = "OP") -> str:
    """Código único y legible. Nada comercial se borra, así que el contador no retrocede."""
    cuantos = await db.scalar(select(func.count()).select_from(Operacion)) or 0
    return f"{prefijo}-{cuantos + 1:06d}"


async def buscar_operacion(db: AsyncSession, operacion_id: uuid.UUID) -> Operacion | None:
    # populate_existing: sin esto, una relación ya cargada en el mapa de identidad no se
    # repuebla y la línea nueva tras un cambio de stand no aparece en la respuesta
    # (detectado por el humo de W2). No se usa expire() porque en asíncrono dispararía
    # cargas perezosas implícitas.
    return await db.scalar(
        select(Operacion)
        .options(selectinload(Operacion.stands))
        .where(Operacion.id == operacion_id)
        .execution_options(populate_existing=True)
    )


async def operacion_activa_de_stand(db: AsyncSession, stand_id: uuid.UUID) -> OperacionStand | None:
    return await db.scalar(
        select(OperacionStand).where(
            OperacionStand.stand_id == stand_id, OperacionStand.activo.is_(True)
        )
    )


async def operaciones_vigentes(
    db: AsyncSession,
    *,
    evento_id: uuid.UUID,
    ejecutivo_id=None,
    fases: list[FaseOperacion] | None = None,
):
    """Por defecto solo las vigentes; con `fases` se filtra lo que pida el panel (docs/03)."""
    fases_buscadas = fases or [
        FaseOperacion.BLOQUEO,
        FaseOperacion.NEGOCIACION,
        FaseOperacion.RESERVA,
    ]
    consulta = (
        select(Operacion)
        .options(selectinload(Operacion.stands))
        .where(
            Operacion.evento_id == evento_id,
            Operacion.fase.in_(fases_buscadas),
        )
        .order_by(Operacion.creado_en.desc())
    )
    if ejecutivo_id is not None:
        consulta = consulta.where(Operacion.ejecutivo_id == ejecutivo_id)
    return list((await db.scalars(consulta)).all())


async def negociaciones_vencidas(db: AsyncSession, *, momento: datetime) -> list[Operacion]:
    consulta = (
        select(Operacion)
        .options(selectinload(Operacion.stands))
        .where(
            Operacion.fase == FaseOperacion.NEGOCIACION,
            Operacion.vence_en.is_not(None),
            Operacion.vence_en <= momento,
        )
    )
    return list((await db.scalars(consulta)).all())


async def retenciones_activas(
    db: AsyncSession, *, evento_id: uuid.UUID, momento: datetime
) -> list[Retencion]:
    consulta = select(Retencion).where(
        Retencion.evento_id == evento_id,
        Retencion.activa.is_(True),
        Retencion.vence_en > momento,
    )
    return list((await db.scalars(consulta)).all())


async def retenciones_de_token(db: AsyncSession, token_sesion: str) -> list[Retencion]:
    consulta = select(Retencion).where(
        Retencion.token_sesion == token_sesion, Retencion.activa.is_(True)
    )
    return list((await db.scalars(consulta)).all())


async def expirar_retenciones_vencidas(db: AsyncSession, *, momento: datetime) -> int:
    """Marca como inactivas las retenciones cuyo plazo ya pasó. Idempotente."""
    resultado = await db.execute(
        update(Retencion)
        .where(Retencion.activa.is_(True), Retencion.vence_en <= momento)
        .values(activa=False, liberada_en=momento)
    )
    return cast(CursorResult[Any], resultado).rowcount or 0


async def liberar_retenciones(
    db: AsyncSession,
    *,
    token_sesion: str,
    momento: datetime,
    stand_ids: list[uuid.UUID] | None = None,
) -> int:
    consulta = (
        update(Retencion)
        .where(Retencion.token_sesion == token_sesion, Retencion.activa.is_(True))
        .values(activa=False, liberada_en=momento)
    )
    if stand_ids:
        consulta = consulta.where(Retencion.stand_id.in_(stand_ids))
    resultado = await db.execute(consulta)
    return cast(CursorResult[Any], resultado).rowcount or 0
