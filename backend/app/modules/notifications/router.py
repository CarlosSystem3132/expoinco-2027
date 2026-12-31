"""Rutas de notificaciones y comunicados (RF-27)."""

import uuid
from datetime import datetime

from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict, Field

from app.core.deps import DBSesion, SoloAdmin, UsuarioActual
from app.modules.notifications import service


class RespuestaNotificacion(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    tipo: str
    titulo: str
    detalle: str | None = None
    leida: bool
    recurso: str | None = None
    creado_en: datetime


class PeticionComunicado(BaseModel):
    titulo: str = Field(min_length=1, max_length=160)
    detalle: str | None = Field(default=None, max_length=500)
    #: «todos» o el id de un ejecutivo concreto (docs/03 «Notificaciones»).
    destino: str = Field(default="todos")


router = APIRouter(tags=["notificaciones"])


@router.get("/notificaciones", response_model=list[RespuestaNotificacion])
async def mis_notificaciones(
    db: DBSesion, usuario: UsuarioActual, solo_no_leidas: bool = False, limite: int = 100
):
    notificaciones = await service.listar(
        db, usuario=usuario, solo_no_leidas=solo_no_leidas, limite=limite
    )
    return [RespuestaNotificacion.model_validate(n) for n in notificaciones]


@router.get("/notificaciones/contador")
async def contador(db: DBSesion, usuario: UsuarioActual):
    return await service.contador(db, usuario=usuario)


@router.post("/notificaciones/{notificacion_id}/leida", response_model=RespuestaNotificacion)
async def marcar_leida(notificacion_id: uuid.UUID, db: DBSesion, usuario: UsuarioActual):
    notificacion = await service.marcar_leida(db, notificacion_id=notificacion_id, usuario=usuario)
    return RespuestaNotificacion.model_validate(notificacion)


@router.post("/notificaciones/leer-todas")
async def marcar_todas(db: DBSesion, usuario: UsuarioActual):
    return await service.marcar_todas(db, usuario=usuario)


@router.post("/admin/comunicados", status_code=201)
async def publicar_comunicado(datos: PeticionComunicado, db: DBSesion, admin: SoloAdmin):
    """Comunicado del Admin a los ejecutivos (RF-11, RF-27)."""
    return await service.crear_comunicado(db, datos=datos, actor=admin)
