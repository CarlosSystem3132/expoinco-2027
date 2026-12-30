"""Acceso a datos de stands, con bloqueo de fila para reservas simultáneas."""
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.catalogo import Stand
from app.models.enums import EstadoStand


async def listar(
    db: AsyncSession,
    *,
    evento_id: uuid.UUID,
    estado: EstadoStand | None = None,
    sector: str | None = None,
    solo_habilitados: bool = False,
) -> list[Stand]:
    consulta = (
        select(Stand).where(Stand.evento_id == evento_id).order_by(Stand.numero, Stand.codigo)
    )
    if estado:
        consulta = consulta.where(Stand.estado == estado)
    if sector:
        consulta = consulta.where(Stand.sector == sector)
    if solo_habilitados:
        consulta = consulta.where(Stand.habilitado.is_(True))
    return list((await db.scalars(consulta)).all())


async def buscar(db: AsyncSession, stand_id: uuid.UUID) -> Stand | None:
    return await db.get(Stand, stand_id)


async def buscar_por_codigo(db: AsyncSession, *, evento_id: uuid.UUID, codigo: str) -> Stand | None:
    return await db.scalar(
        select(Stand).where(Stand.evento_id == evento_id, Stand.codigo == codigo.strip())
    )


async def bloquear_para_actualizar(db: AsyncSession, stand_ids: list[uuid.UUID]) -> list[Stand]:
    """SELECT ... FOR UPDATE en orden estable para evitar interbloqueos.

    Primera barrera contra reservas simultáneas; la segunda son los índices únicos
    parciales de `operacion_stand` y `retencion` (docs/04, RNF-01).
    """
    if not stand_ids:
        return []
    consulta = (
        select(Stand).where(Stand.id.in_(stand_ids)).order_by(Stand.id).with_for_update()
    )
    return list((await db.scalars(consulta)).all())


async def historial_operaciones(db: AsyncSession, stand_id: uuid.UUID):
    from app.models.operaciones import Operacion, OperacionStand

    consulta = (
        select(Operacion)
        .join(OperacionStand, OperacionStand.operacion_id == Operacion.id)
        .where(OperacionStand.stand_id == stand_id)
        .order_by(Operacion.creado_en.desc())
    )
    return list((await db.scalars(consulta)).all())
