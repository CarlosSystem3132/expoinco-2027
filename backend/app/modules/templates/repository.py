"""Acceso a datos de plantillas y sus versiones (RF-06, RF-22)."""

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.documentos import Plantilla, PlantillaVersion
from app.models.enums import EstadoPlantilla


async def buscar(db: AsyncSession, plantilla_id: uuid.UUID) -> Plantilla | None:
    # populate_existing: recarga las versiones aunque la colección estuviera en memoria.
    return await db.scalar(
        select(Plantilla)
        .options(selectinload(Plantilla.versiones))
        .where(Plantilla.id == plantilla_id)
        .execution_options(populate_existing=True)
    )


async def version_publicada(db: AsyncSession, plantilla_id: uuid.UUID) -> PlantillaVersion | None:
    return await db.scalar(
        select(PlantillaVersion).where(
            PlantillaVersion.plantilla_id == plantilla_id,
            PlantillaVersion.estado == EstadoPlantilla.PUBLICADA,
        )
    )


async def listar(
    db: AsyncSession,
    *,
    evento_id: uuid.UUID,
    propietario_id: uuid.UUID | None = None,
    solo_publicadas: bool = False,
    tipo: str | None = None,
) -> list[Plantilla]:
    consulta = (
        select(Plantilla)
        .options(selectinload(Plantilla.versiones))
        .where(Plantilla.evento_id == evento_id)
        .order_by(Plantilla.tipo, Plantilla.nombre)
    )
    if propietario_id is not None:
        consulta = consulta.where(
            (Plantilla.versiones.any(PlantillaVersion.propietario_id == propietario_id))
            | (Plantilla.versiones.any(PlantillaVersion.propietario_id.is_(None)))
        )
    if tipo:
        consulta = consulta.where(Plantilla.tipo == tipo)
    plantillas = list((await db.scalars(consulta)).all())
    if solo_publicadas:
        plantillas = [
            p for p in plantillas if any(v.estado == EstadoPlantilla.PUBLICADA for v in p.versiones)
        ]
    return plantillas


async def crear_plantilla(db: AsyncSession, plantilla: Plantilla) -> Plantilla:
    db.add(plantilla)
    return plantilla


async def crear_version(db: AsyncSession, version: PlantillaVersion) -> PlantillaVersion:
    db.add(version)
    return version
