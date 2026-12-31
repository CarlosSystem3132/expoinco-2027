"""Cuentas bancarias y QR de pago (RF-34, RF-35, docs/03 «Cuentas y QR»).

El Admin registra, edita, activa y desactiva cuentas e imágenes QR. La app consume solo
las activas. La imagen QR es un archivo privado (RNF-10) cuya subida llega en B3: aquí se
registra su referencia.
"""

import uuid
from datetime import date

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import error_no_encontrado
from app.models.catalogo import CuentaPago
from app.models.usuarios import Usuario
from app.modules.audit import service as auditoria

#: Días de antelación con los que un QR se considera «por vencer» (alerta de docs/03).
DIAS_AVISO_QR = 7


def qr_por_vencer(cuenta: CuentaPago) -> bool:
    if cuenta.qr_vence is None:
        return False
    from datetime import timedelta

    return date.today() >= cuenta.qr_vence - timedelta(days=DIAS_AVISO_QR)


async def listar(db: AsyncSession, *, evento_id: uuid.UUID, solo_activas: bool) -> list[CuentaPago]:
    consulta = (
        select(CuentaPago)
        .where(CuentaPago.evento_id == evento_id)
        .order_by(CuentaPago.orden, CuentaPago.banco)
    )
    if solo_activas:
        consulta = consulta.where(CuentaPago.activa.is_(True))
    return list((await db.scalars(consulta)).all())


async def crear(db: AsyncSession, *, datos, actor: Usuario, evento_id: uuid.UUID) -> CuentaPago:
    cuenta = CuentaPago(
        evento_id=evento_id,
        banco=datos.banco.strip(),
        titular=datos.titular.strip(),
        numero=datos.numero.strip(),
        tipo_cuenta=datos.tipo_cuenta.strip(),
        moneda=datos.moneda,
        imagen_qr=datos.imagen_qr,
        qr_vence=datos.qr_vence,
        instrucciones=datos.instrucciones,
        activa=datos.activa,
        orden=datos.orden,
    )
    db.add(cuenta)
    await db.flush()
    auditoria.anotar(
        db,
        actor=actor,
        accion="crear_cuenta_pago",
        entidad="cuenta_pago",
        entidad_id=cuenta.id,
        despues=cuenta,
        evento_id=evento_id,
    )
    await db.commit()
    return cuenta


async def editar(db: AsyncSession, *, cuenta_id: uuid.UUID, datos, actor: Usuario) -> CuentaPago:
    cuenta = await db.get(CuentaPago, cuenta_id)
    if cuenta is None:
        raise error_no_encontrado("Cuenta de pago")
    antes = auditoria.instantanea(cuenta)
    for campo, valor in datos.model_dump(exclude_unset=True).items():
        setattr(cuenta, campo, valor)
    auditoria.anotar(
        db,
        actor=actor,
        accion="editar_cuenta_pago",
        entidad="cuenta_pago",
        entidad_id=cuenta.id,
        antes=antes,
        despues=cuenta,
    )
    await db.commit()
    return cuenta


async def cambiar_activacion(
    db: AsyncSession, *, cuenta_id: uuid.UUID, activa: bool, actor: Usuario
) -> CuentaPago:
    cuenta = await db.get(CuentaPago, cuenta_id)
    if cuenta is None:
        raise error_no_encontrado("Cuenta de pago")
    antes = auditoria.instantanea(cuenta)
    cuenta.activa = activa
    auditoria.anotar(
        db,
        actor=actor,
        accion="activar_cuenta_pago" if activa else "desactivar_cuenta_pago",
        entidad="cuenta_pago",
        entidad_id=cuenta.id,
        antes=antes,
        despues=cuenta,
    )
    await db.commit()
    return cuenta
