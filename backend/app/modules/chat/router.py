"""Esquemas y rutas del chat web, ChatBot y conversaciones (RF-16, RF-52 a RF-55)."""

import uuid
from datetime import datetime

from fastapi import APIRouter, Request
from pydantic import BaseModel, ConfigDict, Field

from app.core.deps import AdminOEjecutivo, DBSesion, EventoActivo, SoloAdmin
from app.core.seguridad_publica import validar_turnstile
from app.modules.chat import chat_web_service, chatbot_service, conversaciones_service

router = APIRouter(tags=["chat"])


# ---------------------------------------------------------------------- esquemas


class PeticionChatWeb(BaseModel):
    mensaje: str = Field(min_length=1, max_length=2000)
    chat_id: uuid.UUID | None = None
    turnstile_token: str | None = Field(default=None, max_length=400)


class PeticionConfigChatWeb(BaseModel):
    mensaje_sin_coincidencia: str | None = Field(default=None, max_length=500)
    caracteres_por_mensaje: int | None = Field(default=None, ge=50, le=2000)
    mensajes_por_ip: int | None = Field(default=None, ge=1, le=200)
    ventana_minutos: int | None = Field(default=None, ge=1, le=120)


class PeticionConsultaChatbot(BaseModel):
    telefono: str = Field(min_length=6, max_length=30)
    #: texto o archivo; el ChatBot nunca lee imágenes ni PDF (RF-54, RF-55).
    tipo: str = Field(default="texto", pattern="^(texto|archivo)$")
    texto: str | None = Field(default=None, max_length=2000)


class PeticionPagoChatbot(BaseModel):
    codigo: str = Field(min_length=4, max_length=40)
    telefono: str = Field(min_length=6, max_length=30)
    forma_pago: str = Field(pattern="^(contado|2_cuotas)$")


class PeticionPropuestaChatbot(BaseModel):
    empresa_id: uuid.UUID


class PeticionEmpresaDirecta(BaseModel):
    razon_social: str = Field(min_length=1, max_length=200)
    correo: str | None = Field(default=None, max_length=180)
    whatsapp: str = Field(min_length=6, max_length=30)
    pais: str = Field(min_length=1, max_length=80)
    contacto_nombre: str | None = Field(default=None, max_length=160)
    origen: str = Field(default="whatsapp", pattern="^(whatsapp|chat|local)$")


class PeticionDerivacion(BaseModel):
    motivo: str | None = Field(default=None, max_length=300)
    empresa_id: uuid.UUID | None = None
    ejecutivo_id: uuid.UUID | None = None


class PeticionConfigChatbot(BaseModel):
    pausa_derivacion_horas: int | None = Field(default=None, ge=1, le=48)


class MensajeConversacion(BaseModel):
    empresa_id: uuid.UUID | None = None
    direccion: str = Field(pattern="^(entrante|saliente)$")
    texto: str = Field(min_length=1, max_length=4000)
    fecha: datetime
    respondido_por: str = Field(pattern="^(regla|ia|humano)$")


class PeticionConversaciones(BaseModel):
    conversaciones: list[MensajeConversacion] = Field(min_length=1, max_length=200)


class RespuestaConversacion(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    empresa_id: uuid.UUID | None = None
    ejecutivo_id: uuid.UUID | None = None
    direccion: str
    texto: str
    fecha: datetime
    respondido_por: str


# ------------------------------------------------------------------ chat web público


@router.post("/public/chat", tags=["publico"])
async def chat_publico(
    datos: PeticionChatWeb, db: DBSesion, evento: EventoActivo, request: Request
):
    """Chat de preguntas frecuentes, sin IA (RF-16, docs/05 §3)."""
    ip = request.client.host if request.client else "desconocida"
    await validar_turnstile(datos.turnstile_token, ip)
    return await chat_web_service.responder(
        db, mensaje=datos.mensaje, chat_id=datos.chat_id, ip=ip, evento=evento
    )


@router.get("/admin/chat/config")
async def ver_config_chat(db: DBSesion, admin: SoloAdmin):
    return await chat_web_service.configuracion(db)


@router.put("/admin/chat/config")
async def guardar_config_chat(
    datos: PeticionConfigChatWeb, db: DBSesion, admin: SoloAdmin, evento: EventoActivo
):
    return await chat_web_service.guardar_configuracion(
        db, datos=datos, actor=admin, evento_id=evento.id
    )


@router.get("/admin/chats")
async def historial_chats(db: DBSesion, admin: SoloAdmin, evento: EventoActivo, limite: int = 100):
    """Historial: fecha, intención, derivación y texto (RF-09)."""
    return await chat_web_service.historial(db, evento_id=evento.id, limite=limite)


# --------------------------------------------------------------- servicios del ChatBot


@router.post("/chatbot/consulta")
async def chatbot_consulta(
    datos: PeticionConsultaChatbot, db: DBSesion, usuario: AdminOEjecutivo, evento: EventoActivo
):
    """El ChatBot consulta la API por cada mensaje (docs/05 §1.9, RF-54, RF-55)."""
    return await chatbot_service.consulta(db, datos=datos, actor=usuario, evento=evento)


@router.post("/chatbot/pago")
async def chatbot_pago(
    datos: PeticionPagoChatbot, db: DBSesion, usuario: AdminOEjecutivo, evento: EventoActivo
):
    """Elegir pago: negociación con precio congelado, cuentas y enlaces (RF-52)."""
    return await chatbot_service.elegir_pago(db, datos=datos, actor=usuario, evento=evento)


@router.post("/chatbot/propuesta")
async def chatbot_propuesta(
    datos: PeticionPropuestaChatbot, db: DBSesion, usuario: AdminOEjecutivo, evento: EventoActivo
):
    """Enlace de propuesta solo con plantilla oficial publicada y precios vigentes (RF-53)."""
    return await chatbot_service.propuesta(db, datos=datos, actor=usuario, evento=evento)


@router.post("/chatbot/empresa")
async def chatbot_empresa(
    datos: PeticionEmpresaDirecta, db: DBSesion, usuario: AdminOEjecutivo, evento: EventoActivo
):
    """Cliente que escribe directo (docs/05 §4): duplicados y cartera."""
    return await chatbot_service.empresa_directa(db, datos=datos, actor=usuario, evento=evento)


@router.get("/chatbot/contexto")
async def chatbot_contexto(db: DBSesion, usuario: AdminOEjecutivo, evento: EventoActivo):
    """Reglas obligatorias y guiones con datos en vivo (docs/08 «Orden de respuesta»)."""
    return await chatbot_service.contexto(db, evento=evento)


@router.post("/chatbot/derivar")
async def chatbot_derivar(
    datos: PeticionDerivacion, db: DBSesion, usuario: AdminOEjecutivo, evento: EventoActivo
):
    """Avisa al ejecutivo y pausa el chat (docs/08 «Derivación»)."""
    return await chatbot_service.derivar(db, datos=datos, actor=usuario, evento=evento)


@router.get("/admin/chatbot/config")
async def ver_config_chatbot(db: DBSesion, admin: SoloAdmin):
    return await chatbot_service.configuracion_chatbot(db)


@router.put("/admin/chatbot/config")
async def guardar_config_chatbot(
    datos: PeticionConfigChatbot, db: DBSesion, admin: SoloAdmin, evento: EventoActivo
):
    return await chatbot_service.guardar_configuracion_chatbot(
        db, datos=datos, actor=admin, evento_id=evento.id
    )


# ------------------------------------------------------------------- conversaciones


@router.post("/conversaciones", status_code=201)
async def subir_conversaciones(
    datos: PeticionConversaciones, db: DBSesion, usuario: AdminOEjecutivo, evento: EventoActivo
):
    """La app sube la cola al recuperar conexión. Solo empresas registradas (docs/08)."""
    return await conversaciones_service.registrar_lote(
        db, datos=datos, actor=usuario, evento=evento
    )


@router.get("/conversaciones", response_model=list[RespuestaConversacion])
async def listar_conversaciones(
    db: DBSesion,
    usuario: AdminOEjecutivo,
    evento: EventoActivo,
    empresa_id: uuid.UUID | None = None,
    limite: int = 100,
):
    """El Admin consulta con auditoría; el ejecutivo ve las de su cartera (docs/08)."""
    conversaciones = await conversaciones_service.listar(
        db, actor=usuario, evento=evento, empresa_id=empresa_id, limite=limite
    )
    return [RespuestaConversacion.model_validate(c) for c in conversaciones]
