"""Detección de empresas duplicadas (docs/07 «Empresas y cartera», RF-50).

Duplicado = coincide correo O WhatsApp: si al menos uno coincide, la empresa no se guarda
(alta, edición, CSV, web y ChatBot). Los dos se comparan normalizados: correo en minúsculas
y WhatsApp en E.164.
"""

import uuid
from dataclasses import dataclass

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.telefonos import normalizar_whatsapp
from app.models.empresas import Empresa


def normalizar_correo(correo: str | None) -> str | None:
    return correo.strip().lower() if correo and correo.strip() else None


def normalizar_whatsapp_o_error(whatsapp: str | None) -> str | None:
    """Normaliza a E.164; un número inválido no se acepta (docs/04 «Restricciones»)."""
    if not whatsapp or not whatsapp.strip():
        return None
    return normalizar_whatsapp(whatsapp)


@dataclass
class ResultadoDuplicado:
    """Qué coincidió y con qué empresa, para poder informarlo sin guardar nada."""

    empresa: Empresa
    coincide_correo: bool
    coincide_whatsapp: bool


async def buscar_duplicado(
    db: AsyncSession,
    *,
    evento_id: uuid.UUID,
    correo: str | None = None,
    whatsapp: str | None = None,
    excluir_id: uuid.UUID | None = None,
) -> list[ResultadoDuplicado]:
    """Empresas existentes cuyo correo O WhatsApp coincide con los datos dados."""
    correo_norm = normalizar_correo(correo)
    whatsapp_norm = None
    if whatsapp and whatsapp.strip():
        try:
            whatsapp_norm = normalizar_whatsapp(whatsapp)
        except Exception:
            whatsapp_norm = whatsapp.strip()

    condiciones = []
    if correo_norm:
        condiciones.append(Empresa.correo_normalizado == correo_norm)
    if whatsapp_norm:
        condiciones.append(Empresa.whatsapp_normalizado == whatsapp_norm)
    if not condiciones:
        return []

    consulta = select(Empresa).where(Empresa.evento_id == evento_id, or_(*condiciones))
    if excluir_id is not None:
        consulta = consulta.where(Empresa.id != excluir_id)
    encontradas = list((await db.scalars(consulta)).all())
    return [
        ResultadoDuplicado(
            empresa=e,
            coincide_correo=bool(correo_norm and e.correo_normalizado == correo_norm),
            coincide_whatsapp=bool(whatsapp_norm and e.whatsapp_normalizado == whatsapp_norm),
        )
        for e in encontradas
    ]


async def es_duplicado(
    db: AsyncSession,
    *,
    evento_id: uuid.UUID,
    correo: str | None = None,
    whatsapp: str | None = None,
    excluir_id: uuid.UUID | None = None,
) -> bool:
    return bool(
        await buscar_duplicado(
            db, evento_id=evento_id, correo=correo, whatsapp=whatsapp, excluir_id=excluir_id
        )
    )
