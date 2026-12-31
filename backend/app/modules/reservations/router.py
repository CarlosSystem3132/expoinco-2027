"""Rutas de retenciones y operaciones (RF-14, RF-42, RF-51, docs/05 §1)."""

import uuid

from fastapi import APIRouter, Request, status

from app.core.deps import AdminOEjecutivo, DBSesion, EventoActivo
from app.core.seguridad_publica import (
    buscar_respuesta_previa,
    exigir_tasa,
    guardar_respuesta,
    hash_ip,
    validar_turnstile,
)
from app.models.enums import FaseOperacion, Rol
from app.modules.reservations import repository, schemas, service, web_service

router = APIRouter(tags=["reservas y ventas"])


@router.post("/public/retenciones", response_model=schemas.RespuestaRetencion, tags=["publico"])
async def retener_stands(datos: schemas.PeticionRetener, db: DBSesion, evento: EventoActivo):
    """Retiene todos los stands o ninguno, mientras se llena el formulario (RF-51)."""
    stands, vence, minutos = await service.crear_retencion(
        db, stand_ids=datos.stands, token_sesion=datos.token_sesion, evento=evento
    )
    return schemas.RespuestaRetencion(
        stands=stands, token_sesion=datos.token_sesion, vence_en=vence, minutos=minutos
    )


@router.delete("/public/retenciones/{token}", status_code=status.HTTP_200_OK, tags=["publico"])
async def liberar_retencion(token: str, db: DBSesion, stands: list[uuid.UUID] | None = None):
    """Cancelar el formulario libera los stands de inmediato (docs/05 §1.4)."""
    liberadas = await service.liberar_retencion(db, token_sesion=token, stand_ids=stands)
    return {"liberadas": liberadas}


@router.post(
    "/public/reservas",
    response_model=schemas.RespuestaReservaWeb,
    status_code=201,
    tags=["publico"],
)
async def confirmar_reserva_web(
    datos: schemas.PeticionReservaWeb, db: DBSesion, evento: EventoActivo, request: Request
):
    """Flujo completo de docs/05 §1: retención, duplicados, bloqueo, constancia y wa.me."""
    ip = request.client.host if request.client else "desconocida"
    ip_hash = hash_ip(ip)
    exigir_tasa(f"reserva:{ip_hash}", maximo=10, ventana_segundos=600)
    await validar_turnstile(datos.turnstile_token, ip)

    clave = request.headers.get("Idempotency-Key")
    previa = buscar_respuesta_previa(clave, "POST /public/reservas")
    if previa is not None:
        from fastapi.responses import JSONResponse

        return JSONResponse(status_code=previa[0], content=previa[1])

    resultado = await web_service.confirmar_reserva_web(db, datos=datos, evento=evento, ip=ip)
    guardar_respuesta(clave, "POST /public/reservas", 201, resultado)
    return resultado


@router.post("/operaciones", response_model=schemas.RespuestaOperacion, status_code=201)
async def iniciar_venta(
    datos: schemas.PeticionIniciarNegociacion,
    db: DBSesion,
    usuario: AdminOEjecutivo,
    evento: EventoActivo,
):
    """Venta directa desde el plano: Disponible -> En negociación (docs/07)."""
    operacion = await service.iniciar_negociacion(db, datos=datos, evento=evento, usuario=usuario)
    return await service.respuesta_operacion(db, operacion)


@router.get("/operaciones", response_model=list[schemas.RespuestaOperacion])
async def listar_operaciones(
    db: DBSesion,
    usuario: AdminOEjecutivo,
    evento: EventoActivo,
    fase: FaseOperacion | None = None,
    incluir_cerradas: bool = False,
):
    """El ejecutivo ve solo las suyas; el Admin, todas (docs/07).

    Sin parámetros devuelve las vigentes (app del ejecutivo). El panel de Reservas y ventas
    pide `incluir_cerradas=true` para ver también ventas, canceladas y expiradas, o `fase`
    para un filtro concreto (docs/03 «Reservas y ventas. Lista y filtros»)."""
    ejecutivo_id = None if usuario.rol == Rol.ADMIN else usuario.id
    fases: list[FaseOperacion] | None = None
    if fase is not None:
        fases = [fase]
    elif incluir_cerradas:
        fases = list(FaseOperacion)
    operaciones = await repository.operaciones_vigentes(
        db, evento_id=evento.id, ejecutivo_id=ejecutivo_id, fases=fases
    )
    return await service.respuesta_operaciones(db, operaciones)


@router.get("/operaciones/{operacion_id}", response_model=schemas.RespuestaOperacion)
async def obtener_operacion(operacion_id: uuid.UUID, db: DBSesion, usuario: AdminOEjecutivo):
    from app.core.errors import error_no_encontrado

    operacion = await repository.buscar_operacion(db, operacion_id)
    if operacion is None:
        raise error_no_encontrado("Operación")
    service.exigir_propiedad(usuario, operacion)
    return await service.respuesta_operacion(db, operacion)


@router.post("/operaciones/{operacion_id}/transicion", response_model=schemas.RespuestaOperacion)
async def transicion(
    operacion_id: uuid.UUID,
    datos: schemas.PeticionTransicion,
    db: DBSesion,
    usuario: AdminOEjecutivo,
):
    operacion = await service.aplicar_transicion(
        db,
        operacion_id=operacion_id,
        disparador=datos.disparador,
        usuario=usuario,
        motivo=datos.motivo,
    )
    return await service.respuesta_operacion(db, operacion)


@router.post("/operaciones/{operacion_id}/extender", response_model=schemas.RespuestaOperacion)
async def extender(
    operacion_id: uuid.UUID,
    db: DBSesion,
    usuario: AdminOEjecutivo,
    motivo: str | None = None,
):
    operacion = await service.extender_negociacion(
        db, operacion_id=operacion_id, usuario=usuario, motivo=motivo
    )
    return await service.respuesta_operacion(db, operacion)


@router.post("/operaciones/{operacion_id}/cancelar", response_model=schemas.RespuestaOperacion)
async def cancelar(
    operacion_id: uuid.UUID,
    datos: schemas.PeticionCancelar,
    db: DBSesion,
    usuario: AdminOEjecutivo,
):
    operacion = await service.cancelar_negociacion(
        db, operacion_id=operacion_id, usuario=usuario, motivo=datos.motivo
    )
    return await service.respuesta_operacion(db, operacion)
