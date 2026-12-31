"""Archivos privados: subida y descarga con acceso por rol (RNF-10, RF-21, RF-36)."""

import uuid

from fastapi import APIRouter, File, UploadFile
from fastapi.responses import Response

from app.core.almacenamiento import guardar_archivo, leer_archivo
from app.core.deps import AdminOEjecutivo, DBSesion
from app.core.errors import error_no_encontrado
from app.models.documentos import Archivo
from app.models.enums import Rol
from app.modules.documents.schemas import RespuestaArchivo

router = APIRouter(tags=["archivos"])


@router.post("/archivos", response_model=RespuestaArchivo, status_code=201)
async def subir_archivo(db: DBSesion, usuario: AdminOEjecutivo, archivo: UploadFile = File(...)):
    """PDF, JPG o PNG de máximo 5 MB, acceso privado (RNF-10). Sirve de comprobante de pago."""
    contenido = await archivo.read()
    mime = archivo.content_type or "application/octet-stream"
    guardado = await guardar_archivo(
        db, nombre=archivo.filename or "archivo", mime=mime, contenido=contenido
    )
    from app.modules.audit import service as auditoria

    auditoria.anotar(
        db,
        actor=usuario,
        accion="subir_archivo",
        entidad="archivo",
        entidad_id=guardado.id,
        despues={"nombre": guardado.nombre, "mime": mime},
    )
    await db.commit()
    return RespuestaArchivo.model_validate(guardado)


@router.get("/archivos/{archivo_id}")
async def descargar_archivo(archivo_id: uuid.UUID, db: DBSesion, usuario: AdminOEjecutivo):
    """Descarga privada: el Admin cualquiera; el ejecutivo, los que subió o de su cartera."""
    archivo = await db.get(Archivo, archivo_id)
    if archivo is None:
        raise error_no_encontrado("Archivo")
    if usuario.rol != Rol.ADMIN:
        # El ejecutivo solo accede a archivos que él subió (registrado por auditoría de subida).
        from sqlalchemy import select

        from app.models.agente import Auditoria

        subido_por = await db.scalar(
            select(Auditoria.actor_id)
            .where(Auditoria.accion == "subir_archivo", Auditoria.entidad_id == str(archivo_id))
            .limit(1)
        )
        if subido_por != usuario.id:
            from app.core.errors import error_prohibido

            raise error_prohibido("Este archivo no pertenece a su cartera.")
    contenido = await leer_archivo(archivo)
    return Response(
        content=contenido,
        media_type=archivo.mime,
        headers={"Content-Disposition": f'attachment; filename="{archivo.nombre}"'},
    )
