"""Excepciones de venta: cambio de stand y cancelación parcial (docs/07, RF-48).

- Cambio de stand: en Bloqueado o En negociación lo hace el ejecutivo; en Reservado o
  Vendido, el Admin. El stand nuevo debe estar Disponible y toma su precio vigente.
- Cancelación parcial de un paquete: los stands restantes pasan al paquete de su cantidad
  (2: Platino; 1: Básico u Oro) y se recalcula. Con pagos, solo el Admin. Los pagos
  válidos se conservan; la diferencia queda como saldo o como devolución que registra el
  Admin.
"""

import uuid
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import APIError, error_conflicto, error_no_encontrado, error_prohibido
from app.models.catalogo import Paquete, Stand
from app.models.enums import EstadoStand, FaseOperacion, Rol
from app.models.evento import Evento
from app.models.operaciones import Operacion, OperacionStand
from app.models.usuarios import Usuario
from app.modules.audit import service as auditoria
from app.modules.reservations import repository
from app.modules.reservations.pagos_service import pagos_validos
from app.modules.stands import repository as stands_repo
from app.modules.stands import service as stands_service

FASES_DEL_EJECUTIVO = (FaseOperacion.BLOQUEO, FaseOperacion.NEGOCIACION)


async def _recargar(db: AsyncSession, operacion_id: uuid.UUID) -> Operacion:
    """Recarga la operación con sus líneas tras el cambio.

    La consulta usa populate_existing (ver repository.buscar_operacion): la relación debe
    mostrar la línea nueva tras el cambio de stand (detectado por el humo de W2).
    """
    operacion = await repository.buscar_operacion(db, operacion_id)
    if operacion is None:  # pragma: no cover - existe en esta transacción
        raise error_no_encontrado("Operación")
    from app.modules.reservations.service import normalizar_fechas_utc

    return normalizar_fechas_utc(operacion)


async def _recalcular_totales(db: AsyncSession, *, operacion: Operacion) -> None:
    """Recalcula subtotal y total respetando el descuento o la promoción congelados.

    Las líneas activas se leen de la base, no de la relación en memoria: tras un cambio de
    stand la colección cargada podría estar obsoleta.
    """
    from app.modules.pricing.service import calcular_precio_final

    lineas = list(
        (
            await db.scalars(
                select(OperacionStand).where(
                    OperacionStand.operacion_id == operacion.id,
                    OperacionStand.activo.is_(True),
                )
            )
        ).all()
    )
    subtotal = sum((Decimal(linea.precio_aplicado) for linea in lineas), Decimal("0.00"))
    promocion = None
    if operacion.promocion_id:
        from app.models.catalogo import Promocion

        promocion = await db.get(Promocion, operacion.promocion_id)
    total, _ = calcular_precio_final(
        subtotal, promocion=promocion, descuento_pct=Decimal(operacion.descuento_pct or 0)
    )
    operacion.subtotal = subtotal
    operacion.total = total


async def cambiar_stand(
    db: AsyncSession,
    *,
    operacion_id: uuid.UUID,
    stand_actual_id: uuid.UUID,
    stand_nuevo_id: uuid.UUID,
    motivo: str | None,
    actor: Usuario,
    evento: Evento,
) -> Operacion:
    """Cambio de stand con permisos por fase y precio vigente del stand nuevo (docs/07)."""
    operacion = await repository.buscar_operacion(db, operacion_id)
    if operacion is None:
        raise error_no_encontrado("Operación")

    from app.modules.reservations.service import exigir_propiedad

    exigir_propiedad(actor, operacion)

    # Permisos por fase: Bloqueado o En negociación, el ejecutivo; Reservado o Vendido, el Admin.
    if operacion.fase in (FaseOperacion.RESERVA, FaseOperacion.VENTA):
        if actor.rol != Rol.ADMIN:
            raise error_prohibido("Con pagos registrados, el cambio de stand lo hace el Admin.")
    elif operacion.fase not in FASES_DEL_EJECUTIVO:
        raise APIError(
            "fase_no_admite_cambio",
            "Solo se cambia el stand de una operación activa.",
            409,
            {"fase_actual": operacion.fase.value},
        )

    linea = next(
        (linea for linea in operacion.stands if linea.activo and linea.stand_id == stand_actual_id),
        None,
    )
    if linea is None:
        raise error_no_encontrado("El stand indicado no forma parte de esta operación")

    stands = await stands_repo.bloquear_para_actualizar(db, [stand_actual_id, stand_nuevo_id])
    por_id = {s.id: s for s in stands}
    stand_nuevo = por_id.get(stand_nuevo_id)
    if stand_nuevo is None or stand_nuevo.evento_id != evento.id:
        raise error_no_encontrado("Stand nuevo")
    stand_actual = por_id.get(stand_actual_id)

    if not stand_nuevo.habilitado or stand_nuevo.estado != EstadoStand.DISPONIBLE:
        raise error_conflicto("stand_reservado", "Stand reservado, seleccione otro.")

    # El stand nuevo toma su precio vigente (docs/07); si la línea llevaba paquete, el
    # precio del paquete, que es fijo (docs/11 §6.i). En paquete familiar el precio del
    # grupo no cambia: la línea conserva su parte (docs/07 «no se suma»).
    paquete = await db.get(Paquete, linea.paquete_id) if linea.paquete_id else None
    if paquete is not None and paquete.stands_incluidos > 1:
        precio = Decimal(linea.precio_aplicado)
    elif paquete is not None:
        precio = Decimal(paquete.precio)
    else:
        precio = stands_service.precio_vigente(stand_nuevo)

    antes = auditoria.instantanea(operacion)
    linea.activo = False
    db.add(
        OperacionStand(
            operacion_id=operacion.id,
            stand_id=stand_nuevo_id,
            paquete_id=linea.paquete_id,
            grupo_paquete=linea.grupo_paquete,
            precio_aplicado=precio,
            beneficios=linea.beneficios,
            activo=True,
        )
    )

    # El stand retirado vuelve a Disponible; el nuevo toma el estado de la operación.
    if stand_actual is not None:
        stand_actual.estado = EstadoStand.DISPONIBLE
        stand_actual.version += 1
    destino = {
        FaseOperacion.BLOQUEO: EstadoStand.BLOQUEADO,
        FaseOperacion.NEGOCIACION: EstadoStand.NEGOCIACION,
        FaseOperacion.RESERVA: EstadoStand.RESERVADO,
        FaseOperacion.VENTA: EstadoStand.VENDIDO,
    }[operacion.fase]
    stand_nuevo.estado = destino
    stand_nuevo.version += 1

    await db.flush()
    operacion_recargada = await repository.buscar_operacion(db, operacion.id)
    if operacion_recargada is None:  # pragma: no cover - existe en esta transacción
        raise error_no_encontrado("Operación")
    await _recalcular_totales(db, operacion=operacion_recargada)

    auditoria.anotar(
        db,
        actor=actor,
        accion="cambiar_stand",
        entidad="operacion",
        entidad_id=operacion.id,
        antes=antes,
        despues=operacion_recargada,
        motivo=motivo,
    )
    await db.commit()
    return await _recargar(db, operacion.id)


async def cancelacion_parcial(
    db: AsyncSession,
    *,
    operacion_id: uuid.UUID,
    stands_retirar: list[uuid.UUID],
    paquete_destino_id: uuid.UUID | None,
    motivo: str,
    actor: Usuario,
    evento: Evento,
) -> Operacion:
    """Retira stands de una operación con paquete y recalcula (docs/07, RF-48)."""
    operacion = await repository.buscar_operacion(db, operacion_id)
    if operacion is None:
        raise error_no_encontrado("Operación")

    from app.modules.reservations.service import exigir_propiedad

    exigir_propiedad(actor, operacion)

    if operacion.fase not in (
        FaseOperacion.BLOQUEO,
        FaseOperacion.NEGOCIACION,
        FaseOperacion.RESERVA,
        FaseOperacion.VENTA,
    ):
        raise APIError(
            "fase_no_admite_cancelacion_parcial",
            "Solo se hace cancelación parcial sobre una operación activa.",
            409,
            {"fase_actual": operacion.fase.value},
        )

    pagos = await pagos_validos(db, operacion_id=operacion.id)
    if pagos and actor.rol != Rol.ADMIN:
        raise error_prohibido("Con pagos registrados, la cancelación parcial la hace el Admin.")

    activas = [linea for linea in operacion.stands if linea.activo]
    if not any(linea.paquete_id for linea in activas):
        raise APIError(
            "sin_paquete",
            "La operación no tiene paquete: use la cancelación normal o el cambio de stand.",
            409,
        )
    retirar = set(stands_retirar)
    lineas_retiradas = [linea for linea in activas if linea.stand_id in retirar]
    if len(lineas_retiradas) != len(retirar):
        raise error_no_encontrado("Alguno de los stands indicados no está en la operación")
    restantes = [linea for linea in activas if linea.stand_id not in retirar]
    if not restantes:
        raise APIError(
            "quedaria_vacia",
            "No quedaría ningún stand: cancele la operación completa.",
            409,
        )
    if len(restantes) > 2:
        raise APIError(
            "paquete_no_aplicable",
            "La cancelación parcial aplica cuando quedan 2 o 1 stands "
            "de un paquete Platino o Diamante.",
            422,
        )

    # Paquete destino según la cantidad restante (docs/07 y docs/11 §6.h).
    # Los beneficios del paquete destino se cargan con selectinload: acceder a la relación
    # perezosa en asíncrono disparaba un autoflush implícito y fallaba (humo de W2).
    from sqlalchemy.orm import selectinload

    paquete_destino: Paquete | None = None
    if len(restantes) == 2:
        paquete_destino = await db.scalar(
            select(Paquete)
            .options(selectinload(Paquete.beneficios))
            .where(Paquete.evento_id == evento.id, Paquete.nombre == "Platino")
        )
        if paquete_destino is None:
            raise error_no_encontrado("Paquete Platino")
    else:
        if paquete_destino_id is None:
            raise APIError(
                "paquete_destino_requerido",
                "Con un solo stand restante, indique el paquete destino: Básico u Oro.",
                422,
            )
        paquete_destino = await db.scalar(
            select(Paquete)
            .options(selectinload(Paquete.beneficios))
            .where(Paquete.id == paquete_destino_id)
        )
        if paquete_destino is None or paquete_destino.nombre not in ("Básico", "Oro"):
            raise APIError(
                "paquete_destino_invalido",
                "Con un solo stand restante, el paquete destino es Básico u Oro.",
                422,
            )

    antes = auditoria.instantanea(operacion)

    stands = await stands_repo.bloquear_para_actualizar(db, list(retirar))
    for linea in lineas_retiradas:
        linea.activo = False
    for stand in stands:
        stand.estado = EstadoStand.DISPONIBLE
        stand.version += 1

    # Los restantes pasan al paquete de su cantidad y se recalculan. Si el destino es un
    # paquete familiar, su precio incluye los stands y se reparte entre las líneas del grupo
    # (docs/07 «Stands y paquetes», mismo criterio que al asociar).
    destino_familiar = paquete_destino is not None and paquete_destino.stands_incluidos > 1
    grupo_destino = uuid.uuid4() if destino_familiar else None
    for posicion, linea in enumerate(restantes):
        stand_restante = await db.get(Stand, linea.stand_id)
        if stand_restante is None:  # pragma: no cover - la línea lo referencia
            raise error_no_encontrado("Stand")
        if paquete_destino is not None and destino_familiar:
            por_linea = (Decimal(paquete_destino.precio) / len(restantes)).quantize(Decimal("0.01"))
            resto = Decimal(paquete_destino.precio) - por_linea * len(restantes)
            precio = por_linea + (resto if posicion == 0 else Decimal("0"))
        elif paquete_destino is not None:
            precio = Decimal(paquete_destino.precio)
        else:
            precio = stands_service.precio_vigente(stand_restante)
        linea.paquete_id = paquete_destino.id if paquete_destino else None
        linea.grupo_paquete = grupo_destino
        linea.precio_aplicado = precio
        linea.beneficios = (
            "; ".join(b.texto for b in paquete_destino.beneficios) if paquete_destino else None
        )

    await db.flush()
    operacion_recargada = await repository.buscar_operacion(db, operacion.id)
    if operacion_recargada is None:  # pragma: no cover - existe en esta transacción
        raise error_no_encontrado("Operación")
    await _recalcular_totales(db, operacion=operacion_recargada)

    auditoria.anotar(
        db,
        actor=actor,
        accion="cancelacion_parcial",
        entidad="operacion",
        entidad_id=operacion.id,
        antes=antes,
        despues=operacion_recargada,
        motivo=motivo,
    )
    await db.commit()
    return await _recargar(db, operacion.id)
