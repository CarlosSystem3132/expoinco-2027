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


@router.post(
    "/operaciones/{operacion_id}/documento-negociacion",
    response_model=schemas.RespuestaDocumento,
    status_code=201,
)
async def generar_documento_negociacion(
    operacion_id: uuid.UUID,
    db: DBSesion,
    usuario: AdminOEjecutivo,
    evento: EventoActivo,
):
    """Documento con el detalle de la negociación: stands, montos, cuotas y fechas.

    Petición del propietario: se genera desde la ficha de la operación y queda
    registrado como los demás documentos, listo para compartir o enviar por correo.
    """
    documento, _ = await service.generar_documento_negociacion(
        db, operacion_id=operacion_id, actor=usuario, evento=evento
    )
    return schemas.RespuestaDocumento.model_validate(documento)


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
    """Ruta pública del sitio: resuelve el enlace temporal o informa que venció (docs/06).

    Si el enlace apunta a un documento emitido (`documento:<id>`), entrega el PDF
    directamente: es lo que la web ofrece como «Descargar constancia» (docs/05 §1.7,
    RF-14) y lo que el ChatBot comparte por WhatsApp (RF-52, RF-56). El enlace ya
    vencido responde 410 (service.resolver_enlace).
    """
    enlace = await service.resolver_enlace(db, token=token)
    recurso = enlace.recurso or ""
    if recurso.startswith("documento:"):
        import uuid as _uuid

        from fastapi.responses import Response

        from app.core.almacenamiento import leer_archivo
        from app.models.documentos import Archivo, Documento

        try:
            documento_id = _uuid.UUID(recurso.split(":", 1)[1])
        except ValueError:
            documento_id = None
        if documento_id is not None:
            documento = await db.get(Documento, documento_id)
            if documento is not None and documento.archivo_id is not None:
                archivo = await db.get(Archivo, documento.archivo_id)
                if archivo is not None:
                    contenido = await leer_archivo(archivo)
                    return Response(
                        content=contenido,
                        media_type=archivo.mime or "application/pdf",
                        headers={
                            "Content-Disposition":
                                f'inline; filename="{archivo.nombre or "documento.pdf"}"',
                        },
                    )
    return {"tipo": enlace.tipo.value, "recurso": enlace.recurso, "vence_en": enlace.vence_en}
