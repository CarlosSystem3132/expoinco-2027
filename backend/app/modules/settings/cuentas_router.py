"""Rutas de cuentas bancarias y QR (RF-34, RF-35)."""

import uuid

from fastapi import APIRouter

from app.core.deps import AdminOEjecutivo, DBSesion, EventoActivo, SoloAdmin
from app.modules.settings import cuentas_schemas, cuentas_service

router = APIRouter(tags=["cuentas y qr"])


def _respuesta(cuenta) -> cuentas_schemas.RespuestaCuentaPago:
    salida = cuentas_schemas.RespuestaCuentaPago.model_validate(cuenta)
    salida.qr_por_vencer = cuentas_service.qr_por_vencer(cuenta)
    return salida


@router.get("/cuentas", response_model=list[cuentas_schemas.RespuestaCuentaPago])
async def cuentas_activas(db: DBSesion, usuario: AdminOEjecutivo, evento: EventoActivo):
    """La app consume solo las activas (RF-35)."""
    cuentas = await cuentas_service.listar(db, evento_id=evento.id, solo_activas=True)
    return [_respuesta(c) for c in cuentas]


@router.get("/admin/cuentas", response_model=list[cuentas_schemas.RespuestaCuentaPago])
async def listar_cuentas(db: DBSesion, admin: SoloAdmin, evento: EventoActivo):
    cuentas = await cuentas_service.listar(db, evento_id=evento.id, solo_activas=False)
    return [_respuesta(c) for c in cuentas]


@router.post("/admin/cuentas", response_model=cuentas_schemas.RespuestaCuentaPago, status_code=201)
async def crear_cuenta(
    datos: cuentas_schemas.PeticionCuentaPago, db: DBSesion, admin: SoloAdmin, evento: EventoActivo
):
    cuenta = await cuentas_service.crear(db, datos=datos, actor=admin, evento_id=evento.id)
    return _respuesta(cuenta)


@router.patch("/admin/cuentas/{cuenta_id}", response_model=cuentas_schemas.RespuestaCuentaPago)
async def editar_cuenta(
    cuenta_id: uuid.UUID,
    datos: cuentas_schemas.PeticionEditarCuentaPago,
    db: DBSesion,
    admin: SoloAdmin,
):
    cuenta = await cuentas_service.editar(db, cuenta_id=cuenta_id, datos=datos, actor=admin)
    return _respuesta(cuenta)


@router.post(
    "/admin/cuentas/{cuenta_id}/activacion", response_model=cuentas_schemas.RespuestaCuentaPago
)
async def activar_o_desactivar_cuenta(
    cuenta_id: uuid.UUID, activa: bool, db: DBSesion, admin: SoloAdmin
):
    cuenta = await cuentas_service.cambiar_activacion(
        db, cuenta_id=cuenta_id, activa=activa, actor=admin
    )
    return _respuesta(cuenta)
