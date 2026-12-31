"""Rutas de plantillas versionadas y tema de marca (RF-06, RF-22)."""

import uuid

from fastapi import APIRouter

from app.core.deps import AdminOEjecutivo, DBSesion, EventoActivo, SoloAdmin
from app.models.enums import Rol
from app.modules.templates import repository, schemas, service

router = APIRouter(tags=["plantillas"])


@router.get("/plantillas", response_model=list[schemas.RespuestaPlantilla])
async def listar_plantillas(
    db: DBSesion,
    usuario: AdminOEjecutivo,
    evento: EventoActivo,
    tipo: str | None = None,
    solo_publicadas: bool = True,
):
    """El Admin ve todas; el ejecutivo, solo las publicadas (docs/09)."""
    if usuario.rol == Rol.ADMIN:
        plantillas = await repository.listar(
            db, evento_id=evento.id, solo_publicadas=solo_publicadas, tipo=tipo
        )
    else:
        plantillas = await repository.listar(
            db, evento_id=evento.id, propietario_id=usuario.id, solo_publicadas=True, tipo=tipo
        )
    return [schemas.RespuestaPlantilla.model_validate(p) for p in plantillas]


@router.post("/admin/plantillas", response_model=schemas.RespuestaPlantilla, status_code=201)
async def crear_plantilla(
    datos: schemas.PeticionCrearPlantilla, db: DBSesion, admin: SoloAdmin, evento: EventoActivo
):
    plantilla = await service.crear_plantilla(db, datos=datos, actor=admin, evento_id=evento.id)
    recargada = await repository.buscar(db, plantilla.id)
    return schemas.RespuestaPlantilla.model_validate(recargada)


@router.post(
    "/admin/plantillas/{plantilla_id}/versiones",
    response_model=schemas.RespuestaVersion,
    status_code=201,
)
async def nueva_version(
    plantilla_id: uuid.UUID,
    datos: schemas.PeticionNuevaVersion,
    db: DBSesion,
    admin: SoloAdmin,
):
    version = await service.nueva_version(db, plantilla_id=plantilla_id, datos=datos, actor=admin)
    return schemas.RespuestaVersion.model_validate(version)


@router.patch("/plantillas/versiones/{version_id}/cuerpo", response_model=schemas.RespuestaVersion)
async def editar_cuerpo(
    version_id: uuid.UUID,
    datos: schemas.PeticionEditarCuerpo,
    db: DBSesion,
    usuario: AdminOEjecutivo,
):
    version = await service.editar_cuerpo(db, version_id=version_id, datos=datos, actor=usuario)
    return schemas.RespuestaVersion.model_validate(version)


@router.post(
    "/admin/plantillas/versiones/{version_id}/publicar", response_model=schemas.RespuestaVersion
)
async def publicar_version(version_id: uuid.UUID, db: DBSesion, admin: SoloAdmin):
    version = await service.publicar_version(db, version_id=version_id, actor=admin)
    return schemas.RespuestaVersion.model_validate(version)


@router.post("/admin/plantillas/{plantilla_id}/archivar", response_model=schemas.RespuestaPlantilla)
async def archivar_plantilla(plantilla_id: uuid.UUID, db: DBSesion, admin: SoloAdmin):
    await service.archivar_plantilla(db, plantilla_id=plantilla_id, actor=admin)
    recargada = await repository.buscar(db, plantilla_id)
    return schemas.RespuestaPlantilla.model_validate(recargada)


@router.post(
    "/admin/plantillas/versiones/{version_id}/restaurar", response_model=schemas.RespuestaVersion
)
async def restaurar_version(version_id: uuid.UUID, db: DBSesion, admin: SoloAdmin):
    version = await service.restaurar_version(db, version_id=version_id, actor=admin)
    return schemas.RespuestaVersion.model_validate(version)


@router.post(
    "/admin/plantillas/{plantilla_id}/predeterminar", response_model=schemas.RespuestaPlantilla
)
async def predeterminar(plantilla_id: uuid.UUID, db: DBSesion, admin: SoloAdmin):
    await service.predeterminar(db, plantilla_id=plantilla_id, actor=admin)
    recargada = await repository.buscar(db, plantilla_id)
    return schemas.RespuestaPlantilla.model_validate(recargada)


@router.post(
    "/plantillas/versiones/{version_id}/duplicar",
    response_model=schemas.RespuestaPlantilla,
    status_code=201,
)
async def duplicar_publicada(
    version_id: uuid.UUID,
    datos: schemas.PeticionDuplicar,
    db: DBSesion,
    usuario: AdminOEjecutivo,
    evento: EventoActivo,
):
    """El ejecutivo duplica una plantilla publicada; su copia nace publicada para él (RF-22)."""
    copia = await service.duplicar_publicada(
        db, version_id=version_id, nombre=datos.nombre, actor=usuario, evento_id=evento.id
    )
    recargada = await repository.buscar(db, copia.id)
    return schemas.RespuestaPlantilla.model_validate(recargada)


@router.get("/marca")
async def ver_marca(db: DBSesion, usuario: AdminOEjecutivo):
    return await service.marca_vigente(db)


@router.put("/admin/marca")
async def guardar_marca(
    datos: schemas.PeticionMarca, db: DBSesion, admin: SoloAdmin, evento: EventoActivo
):
    return await service.guardar_marca(db, datos=datos, actor=admin, evento_id=evento.id)
