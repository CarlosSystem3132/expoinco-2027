"""Asignación equitativa de empresas a ejecutivos (docs/07, RF-29).

Regla: al ejecutivo activo con menos empresas activas; desempate rotativo.
Excepciones (no se reasigna): propietario existente, registro por el propio ejecutivo,
cliente que le escribe directo, o elección del Admin. El Admin puede dejar sin asignar.
"""

import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.empresas import Empresa
from app.models.enums import EstadoEmpresa, EstadoUsuario, Rol
from app.models.evento import Configuracion
from app.models.usuarios import Usuario

#: Clave de configuración donde vive el turno rotativo del desempate.
CLAVE_ROTACION = "asignacion_rotacion"


async def carga_por_ejecutivo(db: AsyncSession, *, evento_id: uuid.UUID) -> dict[uuid.UUID, int]:
    """Empresas activas por ejecutivo activo del evento."""
    ejecutivos = (
        await db.scalars(
            select(Usuario).where(
                Usuario.rol == Rol.EJECUTIVO, Usuario.estado == EstadoUsuario.ACTIVO
            )
        )
    ).all()
    cargas = {e.id: 0 for e in ejecutivos}
    filas = (
        await db.execute(
            select(Empresa.propietario_id, func.count())
            .where(
                Empresa.evento_id == evento_id,
                Empresa.estado == EstadoEmpresa.ACTIVA,
                Empresa.propietario_id.is_not(None),
            )
            .group_by(Empresa.propietario_id)
        )
    ).all()
    for propietario_id, cuantas in filas:
        if propietario_id in cargas:
            cargas[propietario_id] = cuantas
    return cargas


async def _turno_anterior(db: AsyncSession) -> uuid.UUID | None:
    registro = await db.scalar(select(Configuracion).where(Configuracion.clave == CLAVE_ROTACION))
    if registro is None or not isinstance(registro.valor, dict):
        return None
    try:
        return uuid.UUID(registro.valor.get("ultimo_ejecutivo_id", ""))
    except ValueError:
        return None


async def _guardar_turno(
    db: AsyncSession, *, ejecutivo_id: uuid.UUID, evento_id: uuid.UUID
) -> None:
    registro = await db.scalar(select(Configuracion).where(Configuracion.clave == CLAVE_ROTACION))
    if registro is None:
        db.add(
            Configuracion(
                clave=CLAVE_ROTACION,
                valor={"ultimo_ejecutivo_id": str(ejecutivo_id)},
                version=1,
                evento_id=evento_id,
            )
        )
    else:
        registro.valor = {"ultimo_ejecutivo_id": str(ejecutivo_id)}
        registro.version += 1


async def elegir_ejecutivo(db: AsyncSession, *, evento_id: uuid.UUID) -> Usuario | None:
    """El ejecutivo activo con menos empresas activas; desempate rotativo entre los mínimos.

    Devuelve None si no hay ejecutivos activos: la empresa queda sin asignar (el Admin puede
    dejarla así y hay alerta diaria, docs/07).
    """
    cargas = await carga_por_ejecutivo(db, evento_id=evento_id)
    if not cargas:
        return None
    minima = min(cargas.values())
    candidatos_ids = {eid for eid, carga in cargas.items() if carga == minima}

    candidatos = list(
        (
            await db.scalars(
                select(Usuario)
                .where(Usuario.id.in_(candidatos_ids))
                .order_by(Usuario.creado_en, Usuario.id)
            )
        ).all()
    )
    if not candidatos:
        return None

    # Desempate rotativo: se sigue la lista por orden de creación y se continúa después del
    # último ejecutivo que recibió una asignación.
    ultimo = await _turno_anterior(db)
    elegido = candidatos[0]
    if ultimo is not None:
        ids = [c.id for c in candidatos]
        if ultimo in ids:
            posicion = ids.index(ultimo)
            elegido = candidatos[(posicion + 1) % len(candidatos)]

    await _guardar_turno(db, ejecutivo_id=elegido.id, evento_id=evento_id)
    return elegido
