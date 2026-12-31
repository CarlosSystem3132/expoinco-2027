"""Generación de documentos PDF, archivos privados y enlaces temporales (RF-21, RF-56)."""

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.documentos import Documento, EnlacePublico
from app.models.enums import TipoEnlace


async def crear_documento(db: AsyncSession, documento: Documento) -> Documento:
    db.add(documento)
    return documento


async def buscar_documento(db: AsyncSession, documento_id: uuid.UUID) -> Documento | None:
    return await db.get(Documento, documento_id)


async def documentos_de_empresa(db: AsyncSession, *, empresa_id: uuid.UUID) -> list[Documento]:
    return list(
        (
            await db.scalars(
                select(Documento)
                .where(Documento.empresa_id == empresa_id)
                .order_by(Documento.creado_en.desc())
            )
        ).all()
    )


async def crear_enlace(db: AsyncSession, enlace: EnlacePublico) -> EnlacePublico:
    db.add(enlace)
    return enlace


async def buscar_enlace(db: AsyncSession, token: str) -> EnlacePublico | None:
    return await db.scalar(select(EnlacePublico).where(EnlacePublico.token == token))


TIPOS_ENLACE = tuple(TipoEnlace)
