"""Chat web de preguntas frecuentes, sin IA (RF-09, RF-16, docs/05 §3).

Responde desde las FAQ por palabras clave. Sin coincidencia: mensaje fijo configurable y
ofrece el formulario corto (origen `chat`) y WhatsApp. Se guarda el historial con hash de
IP, intención y derivación; la IP nunca se guarda en claro (RNF-05).
"""

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import error_prohibido
from app.core.seguridad_publica import exigir_tasa, hash_ip
from app.models.documentos import ChatMensaje, ChatWeb
from app.models.enums import Rol
from app.models.evento import Configuracion, Evento
from app.models.usuarios import Usuario
from app.modules.audit import service as auditoria
from app.modules.faq import service as faq_service

CLAVE_CONFIG = "chat_web"

CONFIG_POR_DEFECTO = {
    "mensaje_sin_coincidencia": (
        "En este momento no puedo responder, déjanos tus datos y un ejecutivo te contactará."
    ),
    "caracteres_por_mensaje": 500,
    "mensajes_por_ip": 20,
    "ventana_minutos": 10,
}


async def configuracion(db: AsyncSession) -> dict:
    registro = await db.scalar(select(Configuracion).where(Configuracion.clave == CLAVE_CONFIG))
    valores = dict(CONFIG_POR_DEFECTO)
    if registro is not None and isinstance(registro.valor, dict):
        valores.update({k: v for k, v in registro.valor.items() if v not in (None, "")})
    return valores


async def guardar_configuracion(
    db: AsyncSession, *, datos, actor: Usuario, evento_id: uuid.UUID
) -> dict:
    if actor.rol != Rol.ADMIN:
        raise error_prohibido("Solo el Admin configura el chat web.")
    valores = await configuracion(db)
    cambios = datos.model_dump(exclude_unset=True)
    valores.update({k: v for k, v in cambios.items() if v not in (None, "")})
    registro = await db.scalar(select(Configuracion).where(Configuracion.clave == CLAVE_CONFIG))
    if registro is None:
        db.add(Configuracion(clave=CLAVE_CONFIG, valor=valores, version=1, evento_id=evento_id))
    else:
        registro.valor = valores
        registro.version += 1
    auditoria.anotar(
        db,
        actor=actor,
        accion="configurar_chat_web",
        entidad="configuracion",
        despues={k: str(v) for k, v in cambios.items()},
        evento_id=evento_id,
    )
    await db.commit()
    return valores


def _intencion_de(mensaje: str) -> str:
    limpio = mensaje.strip().lower()
    if any(p in limpio for p in ("precio", "cuesta", "costo", "cuanto")):
        return "precios"
    if any(p in limpio for p in ("reserva", "reservar", "apartar")):
        return "reserva"
    if any(p in limpio for p in ("pago", "pagar", "cuota")):
        return "pagos"
    if any(p in limpio for p in ("donde", "cuando", "fecha", "lugar")):
        return "evento"
    return "otra"


async def responder(
    db: AsyncSession, *, mensaje: str, chat_id: uuid.UUID | None, ip: str, evento: Evento
) -> dict:
    """Responde una pregunta desde las FAQ y guarda el intercambio (RF-16, docs/05 §3)."""
    ajuste = await configuracion(db)
    maximo = int(ajuste["mensajes_por_ip"])
    ventana = int(ajuste["ventana_minutos"]) * 60
    ip_hash = hash_ip(ip)
    exigir_tasa(f"chat:{ip_hash}", maximo=maximo, ventana_segundos=ventana)

    texto = mensaje.strip()[: int(ajuste["caracteres_por_mensaje"])]
    if not texto:
        from app.core.errors import APIError

        raise APIError("mensaje_vacio", "Escriba su pregunta.", 422)

    chat: ChatWeb | None = None
    if chat_id is not None:
        chat = await db.get(ChatWeb, chat_id)
    if chat is None:
        chat = ChatWeb(evento_id=evento.id, ip_hash=ip_hash, intencion=None, derivada=False)
        db.add(chat)
        await db.flush()

    intencion = _intencion_de(texto)
    chat.intencion = chat.intencion or intencion
    db.add(ChatMensaje(chat_id=chat.id, autor="empresa", texto=texto))

    faq, _puntaje = await faq_service.buscar_respuesta(db, evento_id=evento.id, mensaje=texto)
    if faq is not None:
        respuesta = faq.respuesta
        derivada = False
    else:
        respuesta = ajuste["mensaje_sin_coincidencia"]
        derivada = True
        chat.derivada = True
    db.add(ChatMensaje(chat_id=chat.id, autor="sistema", texto=respuesta[:2000]))
    await db.commit()

    salida = {
        "chat_id": str(chat.id),
        "respuesta": respuesta,
        "coincide": faq is not None,
        "faq_id": str(faq.id) if faq else None,
        "intencion": intencion,
        "derivada": derivada,
    }
    if derivada:
        # docs/05 §3: ofrece el formulario corto (origen chat) y WhatsApp.
        salida["ofrecer_formulario"] = True
        salida["mensaje_formulario"] = (
            "Déjenos sus datos en el formulario y un ejecutivo le contactará por WhatsApp."
        )
    return salida


async def historial(db: AsyncSession, *, evento_id: uuid.UUID, limite: int = 100) -> list[dict]:
    """Historial del chat web para el Admin: fecha, intención, derivación y texto (RF-09)."""
    chats = (
        await db.scalars(
            select(ChatWeb)
            .where(ChatWeb.evento_id == evento_id)
            .order_by(ChatWeb.creado_en.desc())
            .limit(min(limite, 500))
        )
    ).all()
    salida = []
    for chat in chats:
        mensajes = (
            await db.scalars(
                select(ChatMensaje)
                .where(ChatMensaje.chat_id == chat.id)
                .order_by(ChatMensaje.creado_en)
            )
        ).all()
        salida.append(
            {
                "id": str(chat.id),
                "fecha": chat.creado_en,
                "intencion": chat.intencion,
                "derivada": chat.derivada,
                "mensajes": [
                    {"autor": m.autor, "texto": m.texto, "fecha": m.creado_en} for m in mensajes
                ],
            }
        )
    return salida
