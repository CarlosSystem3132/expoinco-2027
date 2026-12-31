"""Esquemas y rutas públicas de contacto web (RF-15, docs/05 §2 y §3)."""

from fastapi import APIRouter, Request
from pydantic import BaseModel, Field

from app.core.deps import DBSesion, EventoActivo
from app.core.seguridad_publica import (
    buscar_respuesta_previa,
    exigir_tasa,
    guardar_respuesta,
    hash_ip,
    validar_turnstile,
)
from app.modules.leads import service


class PeticionContactoWeb(BaseModel):
    """Formulario flotante de WhatsApp y formulario corto del chat (docs/03 §2)."""

    empresa: str = Field(min_length=1, max_length=200)
    contacto_nombre: str | None = Field(default=None, max_length=160)
    correo: str | None = Field(default=None, max_length=180)
    rubro: str | None = Field(default=None, max_length=120)
    pais: str = Field(min_length=1, max_length=80)
    whatsapp: str = Field(min_length=6, max_length=30)
    telefono: str | None = Field(default=None, max_length=30)
    consulta: str | None = Field(default=None, max_length=1000)
    #: whatsapp_web: botón flotante · chat: formulario corto del chat (docs/05 §2 y §3).
    origen: str = Field(default="whatsapp_web", pattern="^(whatsapp_web|chat)$")
    turnstile_token: str | None = Field(default=None, max_length=400)


router = APIRouter(tags=["publico"])


@router.post("/public/contactos", status_code=201)
async def contacto_web(
    datos: PeticionContactoWeb, db: DBSesion, evento: EventoActivo, request: Request
):
    """Devuelve el enlace `wa.me` del ejecutivo asignado, con texto y referencia (RF-15)."""
    ip = request.client.host if request.client else "desconocida"
    ip_hash = hash_ip(ip)
    exigir_tasa(f"contacto:{ip_hash}", maximo=10, ventana_segundos=600)
    await validar_turnstile(datos.turnstile_token, ip)

    clave = request.headers.get("Idempotency-Key")
    previa = buscar_respuesta_previa(clave, "POST /public/contactos")
    if previa is not None:
        from fastapi.responses import JSONResponse

        return JSONResponse(status_code=previa[0], content=previa[1])

    resultado = await service.registrar_contacto_web(db, datos=datos, evento=evento)
    guardar_respuesta(clave, "POST /public/contactos", 201, resultado)
    return resultado
