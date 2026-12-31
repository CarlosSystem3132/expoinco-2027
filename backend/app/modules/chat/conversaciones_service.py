"""Conversaciones de WhatsApp de empresas registradas (docs/08 «Privacidad y control»).

Las conversaciones de empresas registradas se guardan en la API; el Admin las consulta con
auditoría y los ejecutivos están informados. Los chats personales no se suben.
"""

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import APIError, error_prohibido
from app.models.documentos import ConversacionWa
from app.models.empresas import Empresa
from app.models.enums import Rol
from app.models.evento import Evento
from app.models.usuarios import Usuario
from app.modules.audit import service as auditoria


async def registrar(db: AsyncSession, *, datos, actor: Usuario, evento: Evento) -> ConversacionWa:
    """La app sube la cola al recuperar conexión. Solo empresas registradas (docs/08)."""
    empresa = await db.get(Empresa, datos.empresa_id) if datos.empresa_id else None
    if empresa is None or empresa.evento_id != evento.id:
        raise APIError(
            "empresa_no_registrada",
            "Solo se guardan conversaciones de empresas registradas en la plataforma "
            "(docs/08): los chats personales no se suben.",
            422,
        )
    if actor.rol != Rol.ADMIN and empresa.propietario_id != actor.id:
        raise error_prohibido("Esta empresa pertenece a otro ejecutivo.")
    if datos.direccion not in ("entrante", "saliente"):
        raise APIError("direccion_invalida", "La dirección es entrante o saliente.", 422)
    if datos.respondido_por not in ("regla", "ia", "humano"):
        raise APIError("respuesta_invalida", "respondido_por es regla, ia o humano.", 422)

    conversacion = ConversacionWa(
        evento_id=evento.id,
        empresa_id=empresa.id,
        ejecutivo_id=empresa.propietario_id,
        direccion=datos.direccion,
        texto=datos.texto.strip(),
        fecha=datos.fecha,
        respondido_por=datos.respondido_por,
    )
    db.add(conversacion)
    await db.flush()
    return conversacion


async def registrar_lote(db: AsyncSession, *, datos, actor: Usuario, evento: Evento) -> dict:
    """Cola completa de la app: se envía al recuperar conexión (docs/04)."""
    guardadas, rechazadas = 0, []
    for item in datos.conversaciones:
        try:
            await registrar(db, datos=item, actor=actor, evento=evento)
            guardadas += 1
        except APIError as error:
            rechazadas.append({"texto": item.texto[:60], "motivo": error.mensaje})
    await db.commit()
    return {"guardadas": guardadas, "rechazadas": rechazadas}


async def listar(
    db: AsyncSession, *, actor: Usuario, evento: Evento, empresa_id: uuid.UUID | None, limite: int
) -> list[ConversacionWa]:
    consulta = (
        select(ConversacionWa)
        .where(ConversacionWa.evento_id == evento.id)
        .order_by(ConversacionWa.fecha.desc())
        .limit(min(limite, 500))
    )
    if empresa_id is not None:
        consulta = consulta.where(ConversacionWa.empresa_id == empresa_id)
    if actor.rol != Rol.ADMIN:
        consulta = consulta.where(ConversacionWa.ejecutivo_id == actor.id)
    conversaciones = list((await db.scalars(consulta)).all())
    if actor.rol == Rol.ADMIN and conversaciones:
        # «El Admin las consulta con auditoría» (docs/08).
        auditoria.anotar(
            db,
            actor=actor,
            accion="consultar_conversaciones",
            entidad="conversacion_wa",
            despues={
                "empresa_id": str(empresa_id) if empresa_id else None,
                "cuantas": len(conversaciones),
            },
            evento_id=evento.id,
        )
        await db.commit()
    return conversaciones
