"""Rutas de retenciones y operaciones (RF-14, RF-42, RF-51)."""
import uuid

from fastapi import APIRouter, status

from app.core.deps import AdminOEjecutivo, DBSesion, EventoActivo, SoloAdmin
from app.modules.reservations import repository, schemas, service
from app.modules.reservations.states import Actor, Disparador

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
    "/public/reservas", response_model=schemas.RespuestaOperacion, status_code=201, tags=["publico"]
)
async def confirmar_reserva_web(
    datos: schemas.PeticionConfirmarReserva, db: DBSesion, evento: EventoActivo
):
    """Reserva confirmada desde la web: Disponible -> Bloqueado (docs/05 §1.5)."""
    return await service.confirmar_reserva(
        db, datos=datos, evento=evento, actor=Actor.EMPRESA
    )


@router.post("/operaciones", response_model=schemas.RespuestaOperacion, status_code=201)
async def iniciar_venta(
    datos: schemas.PeticionIniciarNegociacion, db: DBSesion, usuario: AdminOEjecutivo,
    evento: EventoActivo,
):
    """Venta directa desde el plano: Disponible -> En negociación (docs/07)."""
    return await service.iniciar_negociacion(db, datos=datos, evento=evento, usuario=usuario)


@router.get("/operaciones", response_model=list[schemas.RespuestaOperacion])
async def listar_operaciones(db: DBSesion, usuario: AdminOEjecutivo, evento: EventoActivo):
    """El ejecutivo ve solo las suyas; el Admin, todas (docs/07)."""
    ejecutivo_id = None if usuario.rol.value == "admin" else usuario.id
    return await repository.operaciones_vigentes(db, evento_id=evento.id, ejecutivo_id=ejecutivo_id)


@router.get("/operaciones/{operacion_id}", response_model=schemas.RespuestaOperacion)
async def obtener_operacion(operacion_id: uuid.UUID, db: DBSesion, usuario: AdminOEjecutivo):
    from app.core.errors import error_no_encontrado

    operacion = await repository.buscar_operacion(db, operacion_id)
    if operacion is None:
        raise error_no_encontrado("Operación")
    service.exigir_propiedad(usuario, operacion)
    return operacion


@router.post("/operaciones/{operacion_id}/transicion", response_model=schemas.RespuestaOperacion)
async def transicion(
    operacion_id: uuid.UUID, datos: schemas.PeticionTransicion, db: DBSesion,
    usuario: AdminOEjecutivo,
):
    return await service.aplicar_transicion(
        db, operacion_id=operacion_id, disparador=datos.disparador, usuario=usuario,
        motivo=datos.motivo,
    )


@router.post("/operaciones/{operacion_id}/extender", response_model=schemas.RespuestaOperacion)
async def extender(
    operacion_id: uuid.UUID, db: DBSesion, usuario: AdminOEjecutivo,
    motivo: str | None = None,
):
    return await service.extender_negociacion(
        db, operacion_id=operacion_id, usuario=usuario, motivo=motivo
    )


@router.post("/operaciones/{operacion_id}/cancelar", response_model=schemas.RespuestaOperacion)
async def cancelar(
    operacion_id: uuid.UUID, datos: schemas.PeticionTransicion, db: DBSesion,
    usuario: AdminOEjecutivo,
):
    return await service.cancelar_negociacion(
        db, operacion_id=operacion_id, usuario=usuario, motivo=datos.motivo
    )
