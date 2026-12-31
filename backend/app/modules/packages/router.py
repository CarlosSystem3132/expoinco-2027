"""Rutas de paquetes (RF-05)."""

import uuid

from fastapi import APIRouter, status

from app.core.deps import AdminOEjecutivo, DBSesion, EventoActivo, SoloAdmin
from app.modules.packages import repository, schemas, service

router = APIRouter(tags=["paquetes"])


@router.get("/paquetes", response_model=list[schemas.RespuestaPaquete])
async def listar_paquetes(db: DBSesion, usuario: AdminOEjecutivo, evento: EventoActivo):
    return await repository.listar(db, evento_id=evento.id)


@router.get("/public/paquetes", response_model=list[schemas.RespuestaPaquete], tags=["publico"])
async def paquetes_publicos(db: DBSesion, evento: EventoActivo):
    """El sitio muestra Oro, Platino y Diamante; el Básico lo recibe por defecto cada stand."""
    paquetes = await repository.listar(db, evento_id=evento.id, solo_activos=True)
    return [p for p in paquetes if p.nombre.lower() != "básico"]


@router.post("/admin/paquetes", response_model=schemas.RespuestaPaquete, status_code=201)
async def crear_paquete(
    datos: schemas.PeticionCrearPaquete, db: DBSesion, admin: SoloAdmin, evento: EventoActivo
):
    return await service.crear_paquete(db, datos=datos, actor=admin, evento_id=evento.id)


@router.patch("/admin/paquetes/{paquete_id}", response_model=schemas.RespuestaPaquete)
async def editar_paquete(
    paquete_id: uuid.UUID, datos: schemas.PeticionEditarPaquete, db: DBSesion, admin: SoloAdmin
):
    return await service.editar_paquete(db, paquete_id=paquete_id, datos=datos, actor=admin)


@router.post("/admin/paquetes/{paquete_id}/desactivar", response_model=schemas.RespuestaPaquete)
async def desactivar_paquete(paquete_id: uuid.UUID, db: DBSesion, admin: SoloAdmin):
    return await service.desactivar_paquete(db, paquete_id=paquete_id, actor=admin)


@router.delete("/admin/paquetes/{paquete_id}", status_code=status.HTTP_204_NO_CONTENT)
async def eliminar_paquete(paquete_id: uuid.UUID, db: DBSesion, admin: SoloAdmin):
    await service.eliminar_paquete(db, paquete_id=paquete_id, actor=admin)


@router.post("/admin/paquetes/orden", status_code=status.HTTP_204_NO_CONTENT)
async def reordenar_paquetes(datos: schemas.PeticionReordenar, db: DBSesion, admin: SoloAdmin):
    await service.reordenar(db, orden=datos.orden, actor=admin)
