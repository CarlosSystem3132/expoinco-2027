"""Rutas del plano y el inventario (RF-03, RF-13)."""
import uuid

from fastapi import APIRouter, status

from app.core.deps import AdminOEjecutivo, DBSesion, EventoActivo, SoloAdmin, UsuarioActual
from app.core.errors import error_no_encontrado
from app.models.enums import EstadoStand
from app.modules.reservations import service as reservas_service
from app.modules.stands import repository, schemas, service

router = APIRouter(tags=["stands"])


@router.get("/stands", response_model=list[schemas.RespuestaStand])
async def listar_stands(
    db: DBSesion,
    usuario: AdminOEjecutivo,
    evento: EventoActivo,
    estado: EstadoStand | None = None,
    sector: str | None = None,
):
    """Catálogo completo para el panel y la app. El ocupado/libre lo ve todo el mundo."""
    return await repository.listar(db, evento_id=evento.id, estado=estado, sector=sector)


@router.get("/stands/{stand_id}", response_model=schemas.RespuestaStand)
async def obtener_stand(stand_id: uuid.UUID, db: DBSesion, usuario: AdminOEjecutivo):
    stand = await repository.buscar(db, stand_id)
    if stand is None:
        raise error_no_encontrado("Stand")
    return stand


@router.get("/admin/stands/{stand_id}/historial")
async def historial_stand(stand_id: uuid.UUID, db: DBSesion, admin: SoloAdmin):
    stand = await repository.buscar(db, stand_id)
    if stand is None:
        raise error_no_encontrado("Stand")
    operaciones = await repository.historial_operaciones(db, stand_id)
    return {
        "stand": schemas.RespuestaStand.model_validate(stand),
        "operaciones": [
            {
                "codigo": o.codigo,
                "fase": o.fase.value,
                "origen": o.origen.value,
                "fecha": o.creado_en,
            }
            for o in operaciones
        ],
    }


@router.post("/admin/stands", response_model=schemas.RespuestaStand, status_code=201)
async def crear_stand(
    datos: schemas.PeticionCrearStand, db: DBSesion, admin: SoloAdmin, evento: EventoActivo
):
    return await service.crear_stand(db, datos=datos, actor=admin, evento_id=evento.id)


@router.post("/admin/stands/lote", response_model=schemas.RespuestaLoteStands, status_code=201)
async def crear_lote(
    datos: schemas.PeticionCrearLoteStands, db: DBSesion, admin: SoloAdmin, evento: EventoActivo
):
    creados, omitidos, codigos = await service.crear_lote(
        db, datos=datos, actor=admin, evento_id=evento.id
    )
    return schemas.RespuestaLoteStands(
        creados=creados, omitidos=omitidos, codigos_omitidos=codigos
    )


@router.patch("/admin/stands/{stand_id}", response_model=schemas.RespuestaStand)
async def editar_stand(
    stand_id: uuid.UUID, datos: schemas.PeticionEditarStand, db: DBSesion, admin: SoloAdmin
):
    return await service.editar_stand(db, stand_id=stand_id, datos=datos, actor=admin)


@router.patch("/admin/stands/{stand_id}/habilitacion", response_model=schemas.RespuestaStand)
async def habilitar_stand(
    stand_id: uuid.UUID, datos: schemas.PeticionHabilitarStand, db: DBSesion, admin: SoloAdmin
):
    return await service.habilitar_stand(
        db, stand_id=stand_id, habilitado=datos.habilitado, motivo=datos.motivo, actor=admin
    )


@router.get("/public/stands", response_model=list[schemas.RespuestaStandPublico], tags=["publico"])
async def plano_publico(db: DBSesion, evento: EventoActivo):
    """Plano para el sitio: sin datos del cliente, solo ocupado o libre (docs/07, RF-13)."""
    stands = await repository.listar(db, evento_id=evento.id, solo_habilitados=True)
    retenidos = await reservas_service.stands_retenidos(db, evento_id=evento.id)
    salida = []
    for stand in stands:
        item = schemas.RespuestaStandPublico.model_validate(stand)
        item.estado_web = service.estado_web(stand, retenido=stand.id in retenidos)
        salida.append(item)
    return salida
