"""Configuración del evento, parámetros y rubros (RF-11)."""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.errors import error_conflicto, error_no_encontrado
from app.models.evento import Configuracion, Evento, Rubro
from app.models.usuarios import Usuario
from app.modules.audit import service as auditoria
from app.modules.settings import repository

#: Claves que el panel administra y que el resto del sistema lee (docs/03 «Configuración»).
CLAVES_CONOCIDAS = {
    "empresa": "Datos legales, NIT, correo de envío, contacto, dirección, teléfono, web, logo",
    "horario": "Zona, días, horas y ventana operativa",
    "evento": "Nombre, fecha, lugar y meta de ocupación",
    "reservas": "Retención del formulario, días de negociación y horas de aviso",
    "pagos": "Moneda, tipo de cambio, porcentajes de descuento y fecha límite de saldo",
    "web": "Textos y contactos del sitio",
    "textos_legales": "Cláusulas y textos revisados legalmente",
}


def parametros_vigentes() -> dict:
    """Valores efectivos: manda la base; mientras no exista, el valor de entorno (docs/07)."""
    ajuste = get_settings()
    return {
        "retencion_minutos": ajuste.retencion_minutos,
        "negociacion_dias": ajuste.negociacion_dias,
        "aviso_vencimiento_horas": ajuste.aviso_vencimiento_horas,
        "zona_horaria": ajuste.zona_horaria,
    }


async def crear_evento(db: AsyncSession, *, datos, actor: Usuario) -> Evento:
    if datos.activo:
        for otro in await repository.listar_eventos(db):
            otro.activo = False
    evento = Evento(**datos.model_dump())
    db.add(evento)
    await db.flush()
    auditoria.anotar(
        db,
        actor=actor,
        accion="crear_evento",
        entidad="evento",
        entidad_id=evento.id,
        despues=evento,
        evento_id=evento.id,
    )
    await db.commit()
    return evento


async def guardar_configuracion(db: AsyncSession, *, clave: str, valor, actor: Usuario, evento_id):
    registro = await repository.buscar_configuracion(db, clave)
    if registro is None:
        registro = Configuracion(clave=clave, valor=valor, version=1, evento_id=evento_id)
        db.add(registro)
        antes = None
    else:
        antes = auditoria.instantanea(registro)
        registro.valor = valor
        registro.version += 1
    await db.flush()
    auditoria.anotar(
        db,
        actor=actor,
        accion="guardar_configuracion",
        entidad="configuracion",
        entidad_id=registro.id,
        antes=antes,
        despues=registro,
        evento_id=evento_id,
    )
    await db.commit()
    return registro


async def crear_rubro(db: AsyncSession, *, nombre: str, orden: int, actor: Usuario) -> Rubro:
    if await repository.buscar_rubro_por_nombre(db, nombre) is not None:
        raise error_conflicto("rubro_duplicado", f"Ya existe el rubro {nombre}.")
    rubro = Rubro(nombre=nombre.strip(), orden=orden, activo=True)
    db.add(rubro)
    await db.flush()
    auditoria.anotar(
        db, actor=actor, accion="crear_rubro", entidad="rubro", entidad_id=rubro.id, despues=rubro
    )
    await db.commit()
    return rubro


async def desactivar_rubro(db: AsyncSession, *, rubro_id: uuid.UUID, actor: Usuario) -> Rubro:
    rubro = await repository.buscar_rubro(db, rubro_id)
    if rubro is None:
        raise error_no_encontrado("Rubro")
    rubro.activo = False
    auditoria.anotar(
        db, actor=actor, accion="desactivar_rubro", entidad="rubro", entidad_id=rubro.id
    )
    await db.commit()
    return rubro
