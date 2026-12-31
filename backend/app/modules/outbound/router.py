"""Rutas de envíos, exclusiones y cuenta de correo (docs/06, RF-07, RF-30, RF-57)."""

import uuid

from fastapi import APIRouter

from app.core.deps import AdminOEjecutivo, DBSesion, EventoActivo, SoloAdmin
from app.modules.outbound import schemas, service

router = APIRouter(tags=["correos y envíos"])


@router.post(
    "/documentos/{documento_id}/enviar", response_model=schemas.RespuestaEnvio, status_code=201
)
async def enviar_documento(
    documento_id: uuid.UUID,
    datos: schemas.PeticionEnviarDocumento,
    db: DBSesion,
    usuario: AdminOEjecutivo,
    evento: EventoActivo,
):
    """Envío manual del PDF por el buzón de EMC, con registro de éxito o error (RF-21, RF-30)."""
    envio = await service.enviar_documento_por_correo(
        db,
        documento_id=documento_id,
        destinatario=datos.destinatario,
        asunto=datos.asunto,
        actor=usuario,
        evento=evento,
    )
    return schemas.RespuestaEnvio.model_validate(envio)


@router.post("/correos/enviar", response_model=schemas.RespuestaEnvio, status_code=201)
async def enviar_correo(
    datos: schemas.PeticionEnviarCorreo,
    db: DBSesion,
    usuario: AdminOEjecutivo,
    evento: EventoActivo,
):
    """Correo de texto plano desde plantilla publicada. Manual: nunca automático (RF-57)."""
    envio = await service.enviar_correo_manual(
        db,
        empresa_id=datos.empresa_id,
        plantilla_version_id=datos.plantilla_version_id,
        destinatario=datos.destinatario,
        actor=usuario,
        evento=evento,
    )
    return schemas.RespuestaEnvio.model_validate(envio)


@router.get("/admin/envios", response_model=list[schemas.RespuestaEnvio])
async def listar_envios(
    db: DBSesion, admin: SoloAdmin, estado: str | None = None, limite: int = 100
):
    envios = await service.listar_envios(db, estado=estado, limite=limite)
    return [schemas.RespuestaEnvio.model_validate(e) for e in envios]


@router.post("/admin/envios/{envio_id}/reintentar", response_model=schemas.RespuestaEnvio)
async def reintentar_envio(
    envio_id: uuid.UUID, db: DBSesion, admin: SoloAdmin, evento: EventoActivo
):
    envio = await service.reintentar_envio(db, envio_id=envio_id, actor=admin, evento=evento)
    return schemas.RespuestaEnvio.model_validate(envio)


@router.get("/admin/exclusiones", response_model=list[schemas.RespuestaExclusion])
async def listar_exclusiones(db: DBSesion, admin: SoloAdmin):
    exclusiones = await service.listar_exclusiones(db)
    return [schemas.RespuestaExclusion.model_validate(e) for e in exclusiones]


@router.post("/admin/exclusiones", response_model=schemas.RespuestaExclusion, status_code=201)
async def crear_exclusion(datos: schemas.PeticionExclusion, db: DBSesion, admin: SoloAdmin):
    exclusion = await service.crear_exclusion(db, datos=datos, actor=admin)
    return schemas.RespuestaExclusion.model_validate(exclusion)


@router.delete("/admin/exclusiones/{exclusion_id}", status_code=204)
async def eliminar_exclusion(exclusion_id: uuid.UUID, db: DBSesion, admin: SoloAdmin):
    await service.eliminar_exclusion(db, exclusion_id=exclusion_id, actor=admin)
    return None


@router.get("/admin/cuenta-correo", response_model=schemas.RespuestaCuentaCorreo)
async def ver_cuenta_correo(db: DBSesion, admin: SoloAdmin):
    """La contraseña del buzón nunca se devuelve: solo si está definida (docs/09)."""
    return schemas.RespuestaCuentaCorreo(**(await service.estado_cuenta_correo(db)))


@router.put("/admin/cuenta-correo", response_model=schemas.RespuestaCuentaCorreo)
async def configurar_cuenta_correo(
    datos: schemas.PeticionCuentaCorreo, db: DBSesion, admin: SoloAdmin, evento: EventoActivo
):
    estado = await service.guardar_cuenta_correo(db, datos=datos, actor=admin, evento_id=evento.id)
    return schemas.RespuestaCuentaCorreo(**estado)


@router.post("/admin/cuenta-correo/prueba", response_model=schemas.RespuestaEnvio, status_code=201)
async def enviar_prueba(db: DBSesion, admin: SoloAdmin, evento: EventoActivo):
    envio = await service.enviar_prueba(db, actor=admin, evento=evento)
    return schemas.RespuestaEnvio.model_validate(envio)
