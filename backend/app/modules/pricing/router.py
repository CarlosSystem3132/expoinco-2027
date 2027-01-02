"""Rutas de precios y promociones (RF-04, RF-11, RF-17)."""

import uuid

from fastapi import APIRouter

from app.core.deps import AdminOEjecutivo, DBSesion, EventoActivo, SoloAdmin
from app.modules.pricing import schemas, service

router = APIRouter(tags=["precios y promociones"])


def _respuesta(promocion, vigente: bool) -> schemas.RespuestaPromocion:
    salida = schemas.RespuestaPromocion.model_validate(promocion)
    salida.vigente = vigente
    return salida


@router.get(
    "/public/promociones", response_model=list[schemas.RespuestaPromocion], tags=["publico"]
)
async def promociones_publicas(db: DBSesion, evento: EventoActivo):
    """Promociones vigentes para el sitio (RF-17). Nunca datos de clientes."""
    promociones = await service.listar_promociones(db, evento_id=evento.id, solo_vigentes=True)
    return [_respuesta(p, vigente=True) for p in promociones]


@router.get("/descuento-permitido")
async def descuento_permitido(db: DBSesion, usuario: AdminOEjecutivo):
    """Porcentaje máximo de descuento que el Admin permite a los ejecutivos (docs/07).

    La app lo muestra en el formulario de negociación para que el ejecutivo sepa
    cuánto puede ofrecer sin pedir ampliación."""
    maximo = await service.descuento_maximo_permitido(db)
    return {"descuento_max_pct": str(maximo)}


@router.get("/promociones", response_model=list[schemas.RespuestaPromocion])
async def listar_promociones(db: DBSesion, usuario: AdminOEjecutivo, evento: EventoActivo):
    promociones = await service.listar_promociones(db, evento_id=evento.id)
    return [_respuesta(p, vigente=service.es_vigente(p)) for p in promociones]


@router.post("/admin/promociones", response_model=schemas.RespuestaPromocion, status_code=201)
async def crear_promocion(
    datos: schemas.PeticionPromocion, db: DBSesion, admin: SoloAdmin, evento: EventoActivo
):
    promocion = await service.crear_promocion(db, datos=datos, actor=admin, evento_id=evento.id)
    return _respuesta(promocion, vigente=service.es_vigente(promocion))


@router.patch("/admin/promociones/{promocion_id}", response_model=schemas.RespuestaPromocion)
async def editar_promocion(
    promocion_id: uuid.UUID,
    datos: schemas.PeticionEditarPromocion,
    db: DBSesion,
    admin: SoloAdmin,
):
    promocion = await service.editar_promocion(
        db, promocion_id=promocion_id, datos=datos, actor=admin
    )
    return _respuesta(promocion, vigente=service.es_vigente(promocion))


@router.post(
    "/admin/promociones/{promocion_id}/activacion", response_model=schemas.RespuestaPromocion
)
async def activar_o_desactivar_promocion(
    promocion_id: uuid.UUID, activa: bool, db: DBSesion, admin: SoloAdmin
):
    promocion = await service.cambiar_activacion(
        db, promocion_id=promocion_id, activa=activa, actor=admin
    )
    return _respuesta(promocion, vigente=service.es_vigente(promocion))
