"""Acceso a datos de auditoría. La auditoría es de solo lectura desde la API (docs/03)."""

import uuid
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.agente import Auditoria


def registrar(
    db: AsyncSession,
    *,
    accion: str,
    entidad: str,
    entidad_id: str | uuid.UUID | None = None,
    actor_id: uuid.UUID | None = None,
    actor_nombre: str | None = None,
    antes: str | None = None,
    despues: str | None = None,
    motivo: str | None = None,
    evento_id: uuid.UUID | None = None,
) -> Auditoria:
    """Añade un evento de auditoría a la transacción en curso. No hace commit."""
    registro = Auditoria(
        accion=accion,
        entidad=entidad,
        entidad_id=str(entidad_id) if entidad_id is not None else None,
        actor_id=actor_id,
        actor_nombre=actor_nombre,
        antes=antes,
        despues=despues,
        motivo=motivo,
        evento_id=evento_id,
    )
    db.add(registro)
    return registro


async def listar(
    db: AsyncSession,
    *,
    entidad: str | None = None,
    entidad_id: str | None = None,
    actor_id: uuid.UUID | None = None,
    accion: str | None = None,
    desde: str | None = None,
    hasta: str | None = None,
    limite: int = 100,
    desplazamiento: int = 0,
) -> list[Auditoria]:
    consulta = select(Auditoria).order_by(Auditoria.creado_en.desc())
    if entidad:
        consulta = consulta.where(Auditoria.entidad == entidad)
    if accion:
        consulta = consulta.where(Auditoria.accion == accion)
    if entidad_id:
        consulta = consulta.where(Auditoria.entidad_id == str(entidad_id))
    if actor_id:
        consulta = consulta.where(Auditoria.actor_id == actor_id)
    if desde:
        consulta = consulta.where(Auditoria.creado_en >= datetime.fromisoformat(desde))
    if hasta:
        consulta = consulta.where(Auditoria.creado_en <= datetime.fromisoformat(hasta))
    consulta = consulta.limit(min(limite, 500)).offset(max(desplazamiento, 0))
    return list((await db.scalars(consulta)).all())
