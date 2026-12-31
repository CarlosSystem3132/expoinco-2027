"""Rutas de documentos, archivos privados y enlaces temporales (docs/06, RF-21, RF-56)."""

import uuid

from fastapi import APIRouter, Response

from app.core.deps import AdminOEjecutivo, DBSesion, EventoActivo
from app.modules.documents import repository, schemas, service

router = APIRouter(tags=["documentos"])


@router.post("/documentos", response_model=schemas.RespuestaDocumento, status_code=201)
async def generar_documento(
    datos: schemas.PeticionGenerarDocumento,
    db: DBSesion,
    usuario: AdminOEjecutivo,
    evento: EventoActivo,
):
    """Emite el documento desde una plantilla publicada: PDF de una hoja y registro."""
    documento, _ = await service.generar_documento(db, datos=datos, actor=usuario, evento=evento)
    return schemas.RespuestaDocumento.model_validate(documento)


@router.post("/documentos/previsualizar")
async def previsualizar_documento(
    datos: schemas.PeticionGenerarDocumento,
    db: DBSesion,
    usuario: AdminOEjecutivo,
    evento: EventoActivo,
):
    """Vista previa en PDF sin registrar nada (RF-21)."""
    pdf = await service.previsualizar_documento(db, datos=datos, actor=usuario, evento=evento)
    return Response(content=pdf, media_type="application/pdf")


@router.get("/documentos/{documento_id}/archivo")
async def descargar_documento(documento_id: uuid.UUID, db: DBSesion, usuario: AdminOEjecutivo):
    nombre, contenido = await service.descargar_documento(
        db, documento_id=documento_id, actor=usuario
    )
    return Response(
        content=contenido,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{nombre}"'},
    )


@router.get("/empresas/{empresa_id}/documentos", response_model=list[schemas.RespuestaDocumento])
async def documentos_de_empresa(empresa_id: uuid.UUID, db: DBSesion, usuario: AdminOEjecutivo):
    from app.core.errors import error_no_encontrado, error_prohibido
    from app.models.empresas import Empresa
    from app.models.enums import Rol

    empresa = await db.get(Empresa, empresa_id)
    if empresa is None:
        raise error_no_encontrado("Empresa")
    if usuario.rol != Rol.ADMIN and empresa.propietario_id != usuario.id:
        raise error_prohibido("Esta empresa pertenece a otro ejecutivo.")
    documentos = await repository.documentos_de_empresa(db, empresa_id=empresa_id)
    return [schemas.RespuestaDocumento.model_validate(d) for d in documentos]


@router.post("/enlaces", response_model=schemas.RespuestaEnlace, status_code=201)
async def crear_enlace(
    datos: schemas.PeticionCrearEnlace, db: DBSesion, usuario: AdminOEjecutivo, evento: EventoActivo
):
    """Enlace temporal para QR, contrato modelo, propuesta o constancia (RF-56)."""
    from app.core.config import get_settings

    enlace = await service.crear_enlace_temporal(db, datos=datos, actor=usuario, evento=evento)
    base = (
        get_settings().cors_origenes.split(",")[0].strip() if get_settings().cors_origenes else ""
    )
    salida = schemas.RespuestaEnlace.model_validate(enlace)
    salida.url = f"{base}/enlaces/{enlace.token}" if base else f"/v1/public/enlaces/{enlace.token}"
    return salida


@router.get("/public/enlaces/{token}", tags=["publico"])
async def resolver_enlace_publico(token: str, db: DBSesion):
    """Ruta pública del sitio: resuelve el enlace temporal o informa que venció (docs/06)."""
    enlace = await service.resolver_enlace(db, token=token)
    return {"tipo": enlace.tipo.value, "recurso": enlace.recurso, "vence_en": enlace.vence_en}
