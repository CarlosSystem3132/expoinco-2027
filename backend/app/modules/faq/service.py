"""FAQ del chat web: consulta pública y gestión del Admin (RF-09, RF-16)."""

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import error_no_encontrado, error_prohibido
from app.models.catalogo import FAQ
from app.models.enums import Rol
from app.models.usuarios import Usuario
from app.modules.audit import service as auditoria


async def listar(db: AsyncSession, *, evento_id: uuid.UUID, solo_activas: bool) -> list[FAQ]:
    consulta = select(FAQ).where(FAQ.evento_id == evento_id).order_by(FAQ.pregunta)
    if solo_activas:
        consulta = consulta.where(FAQ.activa.is_(True))
    return list((await db.scalars(consulta)).all())


async def crear(db: AsyncSession, *, datos, actor: Usuario, evento_id: uuid.UUID) -> FAQ:
    if actor.rol != Rol.ADMIN:
        raise error_prohibido("Solo el Admin gestiona las FAQ.")
    faq = FAQ(
        evento_id=evento_id,
        pregunta=datos.pregunta.strip(),
        respuesta=datos.respuesta.strip(),
        palabras_clave=(datos.palabras_clave or "").strip().lower() or None,
        activa=datos.activa,
    )
    db.add(faq)
    await db.flush()
    auditoria.anotar(
        db,
        actor=actor,
        accion="crear_faq",
        entidad="faq",
        entidad_id=faq.id,
        despues=faq,
        evento_id=evento_id,
    )
    await db.commit()
    return faq


async def editar(db: AsyncSession, *, faq_id: uuid.UUID, datos, actor: Usuario) -> FAQ:
    if actor.rol != Rol.ADMIN:
        raise error_prohibido("Solo el Admin gestiona las FAQ.")
    faq = await db.get(FAQ, faq_id)
    if faq is None:
        raise error_no_encontrado("FAQ")
    antes = auditoria.instantanea(faq)
    for campo, valor in datos.model_dump(exclude_unset=True).items():
        if campo == "palabras_clave" and isinstance(valor, str):
            valor = valor.strip().lower() or None
        setattr(faq, campo, valor.strip() if isinstance(valor, str) else valor)
    auditoria.anotar(
        db,
        actor=actor,
        accion="editar_faq",
        entidad="faq",
        entidad_id=faq.id,
        antes=antes,
        despues=faq,
    )
    await db.commit()
    return faq


async def cambiar_activacion(
    db: AsyncSession, *, faq_id: uuid.UUID, activa: bool, actor: Usuario
) -> FAQ:
    if actor.rol != Rol.ADMIN:
        raise error_prohibido("Solo el Admin gestiona las FAQ.")
    faq = await db.get(FAQ, faq_id)
    if faq is None:
        raise error_no_encontrado("FAQ")
    antes = auditoria.instantanea(faq)
    faq.activa = activa
    auditoria.anotar(
        db,
        actor=actor,
        accion="activar_faq" if activa else "desactivar_faq",
        entidad="faq",
        entidad_id=faq.id,
        antes=antes,
        despues=faq,
    )
    await db.commit()
    return faq


def _normalizar(texto: str) -> str:
    limpio = texto.strip().lower()
    for con, sin in (("á", "a"), ("é", "e"), ("í", "i"), ("ó", "o"), ("ú", "u"), ("ñ", "n")):
        limpio = limpio.replace(con, sin)
    return limpio


async def probar(db: AsyncSession, *, evento_id: uuid.UUID, pregunta: str) -> dict:
    """«Probar» una pregunta contra las FAQ activas y ver qué respondería el chat (docs/03)."""
    faq, puntaje = await buscar_respuesta(db, evento_id=evento_id, mensaje=pregunta)
    return {
        "pregunta": pregunta,
        "coincide": faq is not None,
        "faq_id": str(faq.id) if faq else None,
        "pregunta_faq": faq.pregunta if faq else None,
        "respuesta": faq.respuesta if faq else None,
        "puntaje": puntaje,
    }


async def buscar_respuesta(
    db: AsyncSession, *, evento_id: uuid.UUID, mensaje: str
) -> tuple[FAQ | None, int]:
    """Coincidencia por palabras clave y por texto de la pregunta. Sin IA (RF-16)."""
    normalizado = _normalizar(mensaje)
    palabras = {p for p in normalizado.replace("?", " ").replace("¿", " ").split() if len(p) > 2}
    if not palabras:
        return None, 0
    mejor: FAQ | None = None
    mejor_puntaje = 0
    for faq in await listar(db, evento_id=evento_id, solo_activas=True):
        puntaje = 0
        claves = {c.strip() for c in (faq.palabras_clave or "").split(",") if c.strip()}
        for clave in claves:
            if _normalizar(clave) in normalizado:
                puntaje += 2
        pregunta_norm = _normalizar(faq.pregunta)
        puntaje += len(palabras & set(pregunta_norm.split()))
        if puntaje > mejor_puntaje:
            mejor, mejor_puntaje = faq, puntaje
    if mejor_puntaje == 0:
        return None, 0
    return mejor, mejor_puntaje
