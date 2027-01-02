"""Pagos: registro, conciliación, anulación con recálculo y devoluciones (docs/07 «Pagos»).

Reglas que este servicio hace cumplir:

- Moneda base USD; se admite Bs. El Admin fija el tipo de cambio y cada pago guarda el
  aplicado (RF-49).
- Contado o 2 cuotas. Cuota 1 ≥ 50 % del total. Saldo hasta 15 días antes de la feria;
  una venta iniciada a menos de 15 días solo admite contado (docs/11 §2.9).
- Todo pago exige comprobante (o recibo) y número de transacción o recibo, sin repetidos
  (RF-46). El comprobante archivo es obligatorio en cuanto B3 habilite la subida.
- El pago registrado cambia el estado del stand y queda «pendiente de conciliación».
- Solo el Admin anula o corrige un pago, con motivo. El estado se recalcula con los pagos
  válidos: sin primera cuota suficiente vuelve a En negociación (plazo nuevo de 3 días);
  sin pago completo, a Reservado.
- Saldo calculado: total menos pagos no anulados (docs/04 «Restricciones»).
"""

import uuid
from datetime import timedelta
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.errors import APIError, error_conflicto, error_no_encontrado, error_prohibido
from app.core.security import ahora
from app.models.enums import Conciliacion, EstadoStand, FaseOperacion, Rol
from app.models.evento import Evento
from app.models.operaciones import Operacion, Pago
from app.models.usuarios import Usuario
from app.modules.audit import service as auditoria
from app.modules.reservations import repository
from app.modules.reservations.pagos_schemas import PeticionRegistrarPago

CIEN = Decimal("100")


async def pagos_validos(db: AsyncSession, *, operacion_id: uuid.UUID) -> list[Pago]:
    return list(
        (
            await db.scalars(
                select(Pago)
                .where(Pago.operacion_id == operacion_id, Pago.anulado.is_(False))
                .order_by(Pago.numero)
            )
        ).all()
    )


async def total_pagado(db: AsyncSession, *, operacion_id: uuid.UUID) -> Decimal:
    return sum(
        (p.monto_usd for p in await pagos_validos(db, operacion_id=operacion_id)), Decimal("0.00")
    )


async def saldo_de_operacion(db: AsyncSession, *, operacion: Operacion, evento: Evento) -> dict:
    pagado = await total_pagado(db, operacion_id=operacion.id)
    saldo = (Decimal(operacion.total) - pagado).quantize(Decimal("0.01"))
    limite = await fecha_limite_saldo(db, evento=evento)
    compromiso = getattr(operacion, "fecha_compromiso_saldo", None)
    return {
        "total": Decimal(operacion.total),
        "pagado": pagado,
        "saldo": max(saldo, Decimal("0.00")),
        "fecha_limite_saldo": limite.isoformat() if limite else None,
        "saldo_vencido": bool(limite and saldo > 0 and ahora().date() > limite),
        "pagos_validos": len(await pagos_validos(db, operacion_id=operacion.id)),
        "fecha_compromiso_saldo": compromiso.isoformat() if compromiso else None,
        "compromiso_vencido": bool(compromiso and saldo > 0 and ahora().date() > compromiso),
    }


async def _config_pagos(db: AsyncSession) -> dict:
    from app.core.configuracion_bd import leer_configuracion

    return await leer_configuracion(db, clave="pagos", por_defecto={})


async def fecha_limite_saldo(db: AsyncSession, *, evento: Evento):
    """Fecha tope del saldo: la configurada por el Admin o 15 días antes de la feria."""
    valor = await _config_pagos(db)
    texto = valor.get("fecha_limite_saldo")
    if texto:
        from datetime import date

        try:
            return date.fromisoformat(texto)
        except ValueError:
            pass
    return evento.fecha_inicio - timedelta(days=15)


async def tipo_cambio_vigente(db: AsyncSession) -> Decimal | None:
    """El Admin fija el tipo de cambio; sin él no se aceptan pagos en Bs (RF-49)."""
    valores = await _config_pagos(db)
    valor = valores.get("tipo_cambio")
    if valor in (None, ""):
        return None
    try:
        cambio = Decimal(str(valor))
        return cambio if cambio > 0 else None
    except Exception:
        return None


async def registrar_pago(
    db: AsyncSession,
    *,
    operacion_id: uuid.UUID,
    datos: PeticionRegistrarPago,
    actor: Usuario,
    evento: Evento,
) -> Pago:
    """Registra un pago y cambia el estado del stand en la misma transacción (docs/07)."""
    from app.modules.reservations.service import aplicar_transicion, exigir_propiedad

    operacion = await repository.buscar_operacion(db, operacion_id)
    if operacion is None:
        raise error_no_encontrado("Operación")
    exigir_propiedad(actor, operacion)

    if operacion.fase not in (FaseOperacion.NEGOCIACION, FaseOperacion.RESERVA):
        raise APIError(
            "operacion_no_admite_pagos",
            "Solo se registran pagos sobre una negociación activa o una reserva con cuota pagada.",
            409,
            {"fase_actual": operacion.fase.value},
        )

    # Forma de pago: la de la operación o, si no tiene, la que fija este primer pago.
    forma_pago = operacion.forma_pago or datos.forma_pago
    if forma_pago is None:
        raise APIError(
            "forma_pago_requerida",
            "Indique la forma de pago: contado o 2 cuotas.",
            422,
        )
    if operacion.forma_pago and datos.forma_pago and datos.forma_pago != operacion.forma_pago:
        raise APIError(
            "forma_pago_no_coincide",
            f"La operación tiene forma de pago «{operacion.forma_pago}».",
            422,
        )

    # Venta a menos de 15 días de la feria: solo contado (docs/11 §2.9).
    limite = await fecha_limite_saldo(db, evento=evento)
    es_saldo_o_cuota = operacion.fase == FaseOperacion.RESERVA or forma_pago == "2_cuotas"
    if es_saldo_o_cuota and limite and ahora().date() > limite:
        raise APIError(
            "solo_contado",
            "A menos de 15 días de la feria solo se admite el pago al contado.",
            422,
            {"fecha_limite_saldo": limite.isoformat()},
        )

    # Moneda y tipo de cambio aplicado (RF-49).
    moneda = "BOB" if datos.moneda in ("BOB", "Bs") else "USD"
    if moneda == "BOB":
        cambio = await tipo_cambio_vigente(db)
        if cambio is None:
            raise APIError(
                "tipo_cambio_no_definido",
                "El Admin aún no fijó el tipo de cambio: no se aceptan pagos en Bs.",
                422,
            )
        monto_usd = (Decimal(datos.monto) / cambio).quantize(Decimal("0.01"))
        tipo_cambio = cambio
    else:
        monto_usd = Decimal(datos.monto).quantize(Decimal("0.01"))
        tipo_cambio = Decimal("1")

    total = Decimal(operacion.total)
    pagado = await total_pagado(db, operacion_id=operacion.id)

    # Reglas de monto según la fase y la forma de pago (docs/07).
    if operacion.fase == FaseOperacion.NEGOCIACION:
        if forma_pago == "contado":
            if monto_usd != total:
                raise APIError(
                    "monto_no_cubre_total",
                    "El pago al contado debe cubrir el total de la operación.",
                    422,
                    {"total": str(total)},
                )
        else:  # 2 cuotas: la primera cuota debe ser al menos el 50 %
            minimo = (total * Decimal("50") / CIEN).quantize(Decimal("0.01"))
            if monto_usd < minimo:
                raise APIError(
                    "cuota_insuficiente",
                    "La primera cuota debe ser al menos el 50 % del total.",
                    422,
                    {"minimo": str(minimo)},
                )
    else:  # RESERVA: el pago debe completar el saldo
        saldo = total - pagado
        if monto_usd != saldo:
            raise APIError(
                "monto_no_completa_saldo",
                "El pago debe completar el saldo de la operación.",
                422,
                {"saldo": str(saldo)},
            )

    # Número de transacción o recibo sin repetidos (RF-46), por cuenta de pago.
    repetido = await db.scalar(
        select(Pago).where(
            Pago.anulado.is_(False),
            Pago.numero_transaccion == datos.numero_transaccion.strip(),
            Pago.cuenta_pago_id == datos.cuenta_pago_id
            if datos.cuenta_pago_id
            else Pago.cuenta_pago_id.is_(None),
        )
    )
    if repetido is not None:
        raise error_conflicto(
            "transaccion_repetida",
            "Ya existe un pago con ese número de transacción o recibo en esa cuenta.",
        )

    if datos.comprobante_id is not None:
        from app.models.documentos import Archivo

        if await db.get(Archivo, datos.comprobante_id) is None:
            raise error_no_encontrado("Comprobante")

    numero = (
        await db.scalar(
            select(func.count()).select_from(Pago).where(Pago.operacion_id == operacion.id)
        )
        or 0
    ) + 1

    pago = Pago(
        operacion_id=operacion.id,
        numero=numero,
        monto_usd=monto_usd,
        moneda_recibida=moneda,
        monto_recibido=Decimal(datos.monto),
        tipo_cambio=tipo_cambio,
        fecha=ahora(),
        comprobante=datos.comprobante_id,
        numero_transaccion=datos.numero_transaccion.strip(),
        cuenta_pago_id=datos.cuenta_pago_id,
        conciliacion=Conciliacion.PENDIENTE,
        registrado_por=actor.id,
        anulado=False,
    )
    db.add(pago)

    # El pago cambia el estado del stand al registrarse; la conciliación es posterior.
    if operacion.fase == FaseOperacion.NEGOCIACION:
        operacion.forma_pago = forma_pago
        cubre_total = pagado + monto_usd >= total
        from app.modules.reservations.states import Disparador

        disparador = Disparador.PAGO_COMPLETO if cubre_total else Disparador.PRIMERA_CUOTA
    else:
        from app.modules.reservations.states import Disparador

        disparador = Disparador.PAGO_SALDO

    try:
        await aplicar_transicion(
            db,
            operacion_id=operacion.id,
            disparador=disparador,
            usuario=actor,
            motivo=f"Pago {numero} por {monto_usd} USD",
            confirmar=False,
        )
        await db.flush()
    except IntegrityError:
        await db.rollback()
        raise error_conflicto(
            "transaccion_repetida",
            "Ya existe un pago con ese número de transacción o recibo en esa cuenta.",
        ) from None

    auditoria.anotar(
        db,
        actor=actor,
        accion="registrar_pago",
        entidad="pago",
        entidad_id=pago.id,
        despues=pago,
        evento_id=operacion.evento_id,
    )
    await db.commit()
    return pago


async def conciliar_pago(
    db: AsyncSession, *, pago_id: uuid.UUID, accion: str, motivo: str | None, actor: Usuario
) -> Pago:
    """El Admin concilia u observa un pago (RF-46)."""
    if actor.rol != Rol.ADMIN:
        raise error_prohibido("Solo el Admin concilia pagos.")
    pago = await db.get(Pago, pago_id)
    if pago is None:
        raise error_no_encontrado("Pago")
    if pago.anulado:
        raise APIError("pago_anulado", "Un pago anulado no se concilia.", 409)
    antes = auditoria.instantanea(pago)
    pago.conciliacion = (
        Conciliacion.CONCILIADO if accion == "conciliado" else Conciliacion.OBSERVADO
    )
    pago.conciliado_por = actor.id
    auditoria.anotar(
        db,
        actor=actor,
        accion=f"conciliar_pago_{accion}",
        entidad="pago",
        entidad_id=pago.id,
        antes=antes,
        despues=pago,
        motivo=motivo,
    )
    await db.commit()
    return pago


async def anular_pago(
    db: AsyncSession, *, pago_id: uuid.UUID, motivo: str, actor: Usuario, evento: Evento
) -> Operacion:
    """Solo el Admin anula un pago, con motivo. El estado se recalcula (RF-45, docs/07)."""
    if actor.rol != Rol.ADMIN:
        raise error_prohibido("Solo el Admin anula pagos.")

    pago = await db.get(Pago, pago_id)
    if pago is None:
        raise error_no_encontrado("Pago")
    if pago.anulado:
        raise APIError("pago_ya_anulado", "Este pago ya está anulado.", 409)
    operacion = await repository.buscar_operacion(db, pago.operacion_id)
    if operacion is None:
        raise error_no_encontrado("Operación")

    antes_pago = auditoria.instantanea(pago)
    pago.anulado = True
    pago.motivo_anulacion = motivo.strip()
    pago.anulado_por = actor.id

    # Recálculo con los pagos válidos (docs/07 «Pagos»).
    restantes = await total_pagado(db, operacion_id=operacion.id)
    total = Decimal(operacion.total)
    minimo_primera_cuota = (total * Decimal("50") / CIEN).quantize(Decimal("0.01"))

    antes_op = auditoria.instantanea(operacion)
    if restantes >= total and total > 0:
        destino_estado, destino_fase = EstadoStand.VENDIDO, FaseOperacion.VENTA
        disparador_texto = "con pago completo sigue Vendido"
    elif restantes >= minimo_primera_cuota and restantes > 0:
        destino_estado, destino_fase = EstadoStand.RESERVADO, FaseOperacion.RESERVA
        disparador_texto = "sin pago completo vuelve a Reservado"
    else:
        destino_estado, destino_fase = EstadoStand.NEGOCIACION, FaseOperacion.NEGOCIACION
        disparador_texto = (
            "sin primera cuota suficiente vuelve a En negociación, plazo nuevo de 3 días"
        )

    for linea in operacion.stands:
        if not linea.activo:
            continue
        from app.models.catalogo import Stand

        stand = await db.get(Stand, linea.stand_id)
        if stand is not None:
            stand.estado = destino_estado
            stand.version += 1
    operacion.fase = destino_fase
    if destino_fase == FaseOperacion.NEGOCIACION:
        ajuste = get_settings()
        operacion.vence_en = ahora() + timedelta(days=ajuste.negociacion_dias)
        operacion.precio_congelado_en = operacion.precio_congelado_en or ahora()
    else:
        operacion.vence_en = None

    auditoria.anotar(
        db,
        actor=actor,
        accion="anular_pago",
        entidad="pago",
        entidad_id=pago.id,
        antes=antes_pago,
        despues=pago,
        motivo=motivo,
    )
    auditoria.anotar(
        db,
        actor=actor,
        accion="recalculo_por_anulacion",
        entidad="operacion",
        entidad_id=operacion.id,
        antes=antes_op,
        despues=operacion,
        motivo=disparador_texto,
    )
    await db.commit()
    recargada = await repository.buscar_operacion(db, operacion.id)
    if recargada is None:  # pragma: no cover - existe en esta transacción
        raise error_no_encontrado("Operación")
    from app.modules.reservations.service import normalizar_fechas_utc

    return normalizar_fechas_utc(recargada)


async def registrar_devolucion(
    db: AsyncSession, *, pago_id: uuid.UUID, monto: Decimal, motivo: str, actor: Usuario
) -> Pago:
    """El Admin registra la devolución de un pago, con motivo (docs/07, RF-45)."""
    if actor.rol != Rol.ADMIN:
        raise error_prohibido("Solo el Admin registra devoluciones.")
    pago = await db.get(Pago, pago_id)
    if pago is None:
        raise error_no_encontrado("Pago")
    if monto > Decimal(pago.monto_usd):
        raise APIError(
            "devolucion_excede_pago",
            "La devolución no puede superar el monto del pago.",
            422,
        )
    antes = auditoria.instantanea(pago)
    pago.devolucion = monto
    auditoria.anotar(
        db,
        actor=actor,
        accion="registrar_devolucion",
        entidad="pago",
        entidad_id=pago.id,
        antes=antes,
        despues=pago,
        motivo=motivo,
    )
    await db.commit()
    return pago
