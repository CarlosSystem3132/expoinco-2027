"""Rutas de pagos, conciliación y excepciones de venta (docs/06, RF-20, RF-45 a RF-49)."""

import uuid

from fastapi import APIRouter

from app.core.deps import AdminOEjecutivo, DBSesion, EventoActivo, SoloAdmin
from app.modules.reservations import (
    excepciones_service,
    pagos_schemas,
    pagos_service,
    repository,
    schemas,
)
from app.modules.reservations import service as reservations_service

router = APIRouter(tags=["pagos y excepciones"])


@router.post(
    "/operaciones/{operacion_id}/pagos",
    response_model=pagos_schemas.RespuestaPago,
    status_code=201,
)
async def registrar_pago(
    operacion_id: uuid.UUID,
    datos: pagos_schemas.PeticionRegistrarPago,
    db: DBSesion,
    usuario: AdminOEjecutivo,
    evento: EventoActivo,
):
    """El pago cambia el estado del stand y queda pendiente de conciliación (docs/07)."""
    pago = await pagos_service.registrar_pago(
        db, operacion_id=operacion_id, datos=datos, actor=usuario, evento=evento
    )
    return pagos_schemas.RespuestaPago.model_validate(pago)


@router.get("/operaciones/{operacion_id}/pagos", response_model=list[pagos_schemas.RespuestaPago])
async def listar_pagos(
    operacion_id: uuid.UUID,
    db: DBSesion,
    usuario: AdminOEjecutivo,
    evento: EventoActivo,
    incluir_anulados: bool = True,
):
    """Por defecto todos, con su bandera `anulado`, motivo y devolución: el panel y la app
    muestran la historia completa de pagos (docs/03 «Reservas y ventas», criterio de W2).
    Con `incluir_anulados=false` solo los válidos, como antes."""
    from sqlalchemy import select as _select

    from app.core.errors import error_no_encontrado
    from app.models.operaciones import Pago
    from app.modules.reservations.service import exigir_propiedad

    operacion = await repository.buscar_operacion(db, operacion_id)
    if operacion is None:
        raise error_no_encontrado("Operación")
    exigir_propiedad(usuario, operacion)
    if incluir_anulados:
        pagos = list(
            (
                await db.scalars(
                    _select(Pago).where(Pago.operacion_id == operacion_id).order_by(Pago.numero)
                )
            ).all()
        )
    else:
        pagos = await pagos_service.pagos_validos(db, operacion_id=operacion_id)
    return [pagos_schemas.RespuestaPago.model_validate(p) for p in pagos]


@router.get("/operaciones/{operacion_id}/saldo", response_model=pagos_schemas.RespuestaSaldo)
async def saldo(
    operacion_id: uuid.UUID, db: DBSesion, usuario: AdminOEjecutivo, evento: EventoActivo
):
    from app.core.errors import error_no_encontrado
    from app.modules.reservations.service import exigir_propiedad

    operacion = await repository.buscar_operacion(db, operacion_id)
    if operacion is None:
        raise error_no_encontrado("Operación")
    exigir_propiedad(usuario, operacion)
    datos = await pagos_service.saldo_de_operacion(db, operacion=operacion, evento=evento)
    return pagos_schemas.RespuestaSaldo(**datos)


@router.post("/admin/pagos/{pago_id}/conciliar", response_model=pagos_schemas.RespuestaPago)
async def conciliar_pago(
    pago_id: uuid.UUID, datos: pagos_schemas.PeticionConciliarPago, db: DBSesion, admin: SoloAdmin
):
    pago = await pagos_service.conciliar_pago(
        db, pago_id=pago_id, accion=datos.accion, motivo=datos.motivo, actor=admin
    )
    return pagos_schemas.RespuestaPago.model_validate(pago)


@router.post("/admin/pagos/{pago_id}/anular", response_model=schemas.RespuestaOperacion)
async def anular_pago(
    pago_id: uuid.UUID,
    datos: pagos_schemas.PeticionAnularPago,
    db: DBSesion,
    admin: SoloAdmin,
    evento: EventoActivo,
):
    """Solo el Admin anula, con motivo; el estado se recalcula (RF-45, docs/07)."""
    operacion = await pagos_service.anular_pago(
        db, pago_id=pago_id, motivo=datos.motivo, actor=admin, evento=evento
    )
    return await reservations_service.respuesta_operacion(db, operacion)


@router.post("/admin/pagos/{pago_id}/devolucion", response_model=pagos_schemas.RespuestaPago)
async def registrar_devolucion(
    pago_id: uuid.UUID, datos: pagos_schemas.PeticionDevolucion, db: DBSesion, admin: SoloAdmin
):
    pago = await pagos_service.registrar_devolucion(
        db, pago_id=pago_id, monto=datos.monto, motivo=datos.motivo, actor=admin
    )
    return pagos_schemas.RespuestaPago.model_validate(pago)


@router.post("/operaciones/{operacion_id}/cambiar-stand", response_model=schemas.RespuestaOperacion)
async def cambiar_stand(
    operacion_id: uuid.UUID,
    datos: pagos_schemas.PeticionCambiarStand,
    db: DBSesion,
    usuario: AdminOEjecutivo,
    evento: EventoActivo,
):
    operacion = await excepciones_service.cambiar_stand(
        db,
        operacion_id=operacion_id,
        stand_actual_id=datos.stand_actual_id,
        stand_nuevo_id=datos.stand_nuevo_id,
        motivo=datos.motivo,
        actor=usuario,
        evento=evento,
    )
    return await reservations_service.respuesta_operacion(db, operacion)


@router.post(
    "/operaciones/{operacion_id}/cancelar-parcial", response_model=schemas.RespuestaOperacion
)
async def cancelacion_parcial(
    operacion_id: uuid.UUID,
    datos: pagos_schemas.PeticionCancelacionParcial,
    db: DBSesion,
    usuario: AdminOEjecutivo,
    evento: EventoActivo,
):
    operacion = await excepciones_service.cancelacion_parcial(
        db,
        operacion_id=operacion_id,
        stands_retirar=datos.stands_retirar,
        paquete_destino_id=datos.paquete_destino_id,
        motivo=datos.motivo,
        actor=usuario,
        evento=evento,
    )
    return await reservations_service.respuesta_operacion(db, operacion)
