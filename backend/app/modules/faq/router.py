"""Rutas de FAQ: consulta pública del chat y gestión del Admin (RF-09, RF-16)."""

import uuid

from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict, Field

from app.core.deps import DBSesion, EventoActivo, SoloAdmin
from app.modules.faq import service


class PeticionFAQ(BaseModel):
    pregunta: str = Field(min_length=3, max_length=300)
    respuesta: str = Field(min_length=1, max_length=1200)
    palabras_clave: str | None = Field(default=None, max_length=300)
    activa: bool = True


class PeticionEditarFAQ(BaseModel):
    pregunta: str | None = Field(default=None, min_length=3, max_length=300)
    respuesta: str | None = Field(default=None, min_length=1, max_length=1200)
    palabras_clave: str | None = Field(default=None, max_length=300)
    activa: bool | None = None


class RespuestaFAQ(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    pregunta: str
    respuesta: str
    palabras_clave: str | None = None
    activa: bool


class PeticionProbarFAQ(BaseModel):
    pregunta: str = Field(min_length=2, max_length=300)


router = APIRouter(tags=["faq"])


@router.get("/public/faq", response_model=list[RespuestaFAQ], tags=["publico"])
async def faq_publica(db: DBSesion, evento: EventoActivo):
    """Preguntas activas para el chat del sitio (RF-16). Sin datos internos."""
    faqs = await service.listar(db, evento_id=evento.id, solo_activas=True)
    return [RespuestaFAQ.model_validate(f) for f in faqs]


@router.get("/admin/faq", response_model=list[RespuestaFAQ])
async def listar_faq(db: DBSesion, admin: SoloAdmin, evento: EventoActivo):
    faqs = await service.listar(db, evento_id=evento.id, solo_activas=False)
    return [RespuestaFAQ.model_validate(f) for f in faqs]


@router.post("/admin/faq", response_model=RespuestaFAQ, status_code=201)
async def crear_faq(datos: PeticionFAQ, db: DBSesion, admin: SoloAdmin, evento: EventoActivo):
    faq = await service.crear(db, datos=datos, actor=admin, evento_id=evento.id)
    return RespuestaFAQ.model_validate(faq)


@router.patch("/admin/faq/{faq_id}", response_model=RespuestaFAQ)
async def editar_faq(faq_id: uuid.UUID, datos: PeticionEditarFAQ, db: DBSesion, admin: SoloAdmin):
    faq = await service.editar(db, faq_id=faq_id, datos=datos, actor=admin)
    return RespuestaFAQ.model_validate(faq)


@router.post("/admin/faq/{faq_id}/activacion", response_model=RespuestaFAQ)
async def activar_o_desactivar_faq(faq_id: uuid.UUID, activa: bool, db: DBSesion, admin: SoloAdmin):
    faq = await service.cambiar_activacion(db, faq_id=faq_id, activa=activa, actor=admin)
    return RespuestaFAQ.model_validate(faq)


@router.post("/admin/faq/probar")
async def probar_faq(
    datos: PeticionProbarFAQ, db: DBSesion, admin: SoloAdmin, evento: EventoActivo
):
    """«Probar»: qué respondería el chat web a esta pregunta (docs/03)."""
    return await service.probar(db, evento_id=evento.id, pregunta=datos.pregunta)
