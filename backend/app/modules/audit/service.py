"""Servicio de auditoría: serializa el estado antes y después sin filtrar secretos."""

import json
import uuid
from datetime import date, datetime
from decimal import Decimal
from enum import Enum
from typing import Any

from sqlalchemy import inspect as inspeccionar
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.base import BaseModel
from app.modules.audit import repository

#: Campos que nunca se escriben en la auditoría ni en los logs (AGENTS.md).
CAMPOS_SENSIBLES = {"hash", "hash_refresh", "clave_cifrada", "password", "token"}


def _limpiar(valor: Any) -> Any:
    if isinstance(valor, dict):
        return {k: _limpiar(v) for k, v in valor.items() if k not in CAMPOS_SENSIBLES}
    if isinstance(valor, list):
        return [_limpiar(v) for v in valor]
    if isinstance(valor, uuid.UUID):
        return str(valor)
    if isinstance(valor, datetime | date):
        return valor.isoformat()
    if isinstance(valor, Decimal):
        return str(valor)
    if isinstance(valor, Enum):
        return valor.value
    return valor


def instantanea(objeto: BaseModel | dict[str, Any] | None) -> str | None:
    """Foto serializable del estado de una entidad, sin datos sensibles.

    Lee solo los atributos ya cargados en memoria (`state.dict`): acceder con getattr a una
    columna expirada (por ejemplo las de server_default tras un flush) dispararía una carga
    perezosa, imposible en una sesión asíncrona.
    """
    if objeto is None:
        return None
    if isinstance(objeto, dict):
        return json.dumps(_limpiar(objeto), ensure_ascii=False)
    cargados = inspeccionar(objeto).dict
    datos = {
        columna.name: cargados.get(columna.name)
        for columna in objeto.__table__.columns
        if columna.name not in CAMPOS_SENSIBLES
    }
    return json.dumps(_limpiar(datos), ensure_ascii=False)


def anotar(
    db: AsyncSession,
    *,
    actor,
    accion: str,
    entidad: str,
    entidad_id: Any = None,
    antes: Any = None,
    despues: Any = None,
    motivo: str | None = None,
    evento_id: uuid.UUID | None = None,
):
    """Registra el cambio en la misma transacción que lo origina."""
    return repository.registrar(
        db,
        accion=accion,
        entidad=entidad,
        entidad_id=entidad_id,
        actor_id=getattr(actor, "id", None),
        actor_nombre=getattr(actor, "correo", None) or (str(actor) if actor else "sistema"),
        antes=antes if isinstance(antes, str) or antes is None else instantanea(antes),
        despues=despues if isinstance(despues, str) or despues is None else instantanea(despues),
        motivo=motivo,
        evento_id=evento_id,
    )


async def listar(db: AsyncSession, **filtros):
    return await repository.listar(db, **filtros)
