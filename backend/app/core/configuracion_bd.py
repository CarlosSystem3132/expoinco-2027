"""Lectura de configuración guardada en la base con valores por defecto.

Patrón compartido por el chat web, el agente del Admin y el enrutador de IA: cada uno
guarda sus ajustes en la tabla `configuracion` bajo su clave y parte de sus valores por
defecto. Antes estaba triplicado (auditoría técnica posterior a W4)."""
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
