"""Lectura y escritura de configuración guardada en la base con valores por defecto.

Patrón compartido por el chat web, el agente del Admin, el enrutador de IA, correos,
documentos y pagos: cada módulo guarda sus ajustes en la tabla `configuracion` bajo su
clave. Centralizado para evitar consultas y upserts duplicados."""
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.evento import Configuracion


async def leer_configuracion(db: AsyncSession, *, clave: str, por_defecto: dict) -> dict:
    """Valores vigentes de una clave de configuración; los vacíos no pisan el defecto."""
    registro = await db.scalar(select(Configuracion).where(Configuracion.clave == clave))
    valores = dict(por_defecto)
    if registro is not None and isinstance(registro.valor, dict):
        valores.update({k: v for k, v in registro.valor.items() if v not in (None, "")})
    return valores


async def guardar_configuracion_bd(
    db: AsyncSession, *, clave: str, valores: dict, evento_id: uuid.UUID
) -> Configuracion:
    """Crea o actualiza la clave de configuración incrementando su versión."""
    registro = await db.scalar(select(Configuracion).where(Configuracion.clave == clave))
    if registro is None:
        registro = Configuracion(clave=clave, valor=valores, version=1, evento_id=evento_id)
        db.add(registro)
    else:
        registro.valor = valores
        registro.version += 1
    return registro
