"""Retenciones y operaciones sobre stands (docs/07, docs/05 §1, RF-14, RF-42, RF-51).

Reglas que este servicio hace cumplir:

- Ningún stand se compromete dos veces: bloqueo de fila más índices únicos parciales.
- La retención dura lo configurado y no es un estado del stand.
- El bloqueo no vence nunca; solo lo cambia el ejecutivo asignado o el Admin.
- El precio y la promoción se congelan al iniciar la negociación.
- Cada cambio deja un evento de auditoría en la misma transacción.
"""

import uuid
from datetime import UTC, timedelta
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import get_settings
from app.core.errors import APIError, error_conflicto, error_no_encontrado, error_prohibido
from app.core.security import ahora
from app.models.catalogo import Paquete, Stand
from app.models.enums import EstadoStand, FaseOperacion, Rol
from app.models.evento import Evento
from app.models.operaciones import Operacion, OperacionStand, Retencion
from app.models.usuarios import Usuario
from app.modules.audit import service as auditoria
from app.modules.reservations import repository, schemas
from app.modules.reservations.states import Actor, Disparador, validar_transicion
from app.modules.stands import repository as stands_repo
from app.modules.stands import service as stands_service


def _actor_de(usuario: Usuario) -> Actor:
    return Actor.ADMIN if usuario.rol == Rol.ADMIN else Actor.EJECUTIVO


def exigir_propiedad(usuario: Usuario, operacion: Operacion) -> None:
    """El ejecutivo solo opera su cartera; el Admin, todas (docs/07)."""
    if usuario.rol == Rol.ADMIN:
        return
    if operacion.ejecutivo_id is not None and operacion.ejecutivo_id != usuario.id:
        raise error_prohibido("Esta operación pertenece a otro ejecutivo.")


CAMPOS_FECHA_OPERACION = ("vence_en", "bloqueado_en", "precio_congelado_en", "creado_en")


def normalizar_fechas_utc(operacion: Operacion) -> Operacion:
    """SQLite devuelve fechas sin zona al recargar: se normalizan a UTC, como en vencida()."""
    for campo in CAMPOS_FECHA_OPERACION:
        valor = getattr(operacion, campo, None)
        if valor is not None and valor.tzinfo is None:
            setattr(operacion, campo, valor.replace(tzinfo=UTC))
    return operacion


async def _recargar_operacion(db: AsyncSession, operacion_id: uuid.UUID) -> Operacion:
    """Recarga la operación con sus stands: en asíncrono las relaciones no se cargan solas.

    La consulta usa populate_existing (ver repository.buscar_operacion): tras un cambio de
    stand la relación debe mostrar la línea nueva (detectado por el humo de W2).
    """
    operacion = await repository.buscar_operacion(db, operacion_id)
    if operacion is None:  # pragma: no cover - acaba de escribirse en esta transacción
        raise error_no_encontrado("Operación")
    return normalizar_fechas_utc(operacion)


async def respuesta_operacion(db: AsyncSession, operacion: Operacion) -> schemas.RespuestaOperacion:
    """Respuesta de operación con el código visible de cada stand en sus líneas."""
    salida = schemas.RespuestaOperacion.model_validate(operacion)
    await _poner_codigos(db, [salida])
    return salida


async def respuesta_operaciones(
    db: AsyncSession, operaciones: list[Operacion]
) -> list[schemas.RespuestaOperacion]:
    salidas = [schemas.RespuestaOperacion.model_validate(o) for o in operaciones]
    await _poner_codigos(db, salidas)
    return salidas


async def _poner_codigos(db: AsyncSession, salidas: list[schemas.RespuestaOperacion]) -> None:
    """RespuestaLineaStand.codigo no es columna del modelo: se completa desde el stand."""
    ids = {linea.stand_id for salida in salidas for linea in salida.stands}
    if not ids:
        return
    filas = await db.execute(select(Stand.id, Stand.codigo).where(Stand.id.in_(ids)))
    codigos = {fila.id: fila.codigo for fila in filas}
    for salida in salidas:
        for linea in salida.stands:
            linea.codigo = codigos.get(linea.stand_id)


async def stands_retenidos(db: AsyncSession, *, evento_id: uuid.UUID) -> set[uuid.UUID]:
    momento = ahora()
    await repository.expirar_retenciones_vencidas(db, momento=momento)
    return {
        r.stand_id
        for r in await repository.retenciones_activas(db, evento_id=evento_id, momento=momento)
    }


# ---------------------------------------------------------------- retenciones


async def crear_retencion(
    db: AsyncSession, *, stand_ids: list[uuid.UUID], token_sesion: str, evento: Evento
):
    """Retiene todos los stands o ninguno (docs/05 §1.2, RF-51)."""
    ajuste = get_settings()
    momento = ahora()
    await repository.expirar_retenciones_vencidas(db, momento=momento)

    stands = await stands_repo.bloquear_para_actualizar(db, list(stand_ids))
    if len(stands) != len(set(stand_ids)):
        raise error_no_encontrado("Alguno de los stands indicados")

    ajenas = {
        r.stand_id
        for r in await repository.retenciones_activas(db, evento_id=evento.id, momento=momento)
        if r.token_sesion != token_sesion
    }

    ocupados = [
        s.codigo
        for s in stands
        if not s.habilitado or s.estado != EstadoStand.DISPONIBLE or s.id in ajenas
    ]
    if ocupados:
        # Se confirma la caducidad de retenciones vencidas (lo único escrito hasta aquí) y se
        # sueltan los bloqueos de fila. Un rollback expiraría los objetos del llamador, algo
        # problemático en sesiones asíncronas.
        await db.commit()
        raise error_conflicto(
            "stand_reservado",
            "Stand reservado, seleccione otro.",
            {"stands_no_disponibles": ocupados},
        )

    vence = momento + timedelta(minutes=ajuste.retencion_minutos)
    try:
        for stand in stands:
            db.add(
                Retencion(
                    evento_id=evento.id,
                    stand_id=stand.id,
                    token_sesion=token_sesion,
                    vence_en=vence,
                    activa=True,
                )
            )
        await db.commit()
    except IntegrityError:
        # Otra persona se adelantó: el índice único parcial es la garantía final.
        await db.rollback()
        raise error_conflicto("stand_reservado", "Stand reservado, seleccione otro.") from None

    return [s.id for s in stands], vence, ajuste.retencion_minutos


async def liberar_retencion(
    db: AsyncSession, *, token_sesion: str, stand_ids: list[uuid.UUID] | None = None
) -> int:
    liberadas = await repository.liberar_retenciones(
        db, token_sesion=token_sesion, momento=ahora(), stand_ids=stand_ids
    )
    await db.commit()
    return liberadas


async def expirar_retenciones(db: AsyncSession) -> int:
    """Tarea programada. Repetible sin duplicar (docs/06)."""
    cuantas = await repository.expirar_retenciones_vencidas(db, momento=ahora())
    await db.commit()
    return cuantas


# ---------------------------------------------------------------- operaciones


def precio_de_linea(stand: Stand, paquete: Paquete | None) -> Decimal:
    """El precio del paquete reemplaza el de sus stands (docs/07)."""
    if paquete is not None:
        return Decimal(paquete.precio)
    return stands_service.precio_vigente(stand)


async def _asociar_stands(
    db: AsyncSession, *, operacion: Operacion, stands: list[Stand], lineas
) -> Decimal:
    """Asocia las líneas y devuelve el subtotal (docs/07 «Stands y paquetes»).

    El precio del paquete superior REEMPLAZA el de sus stands y no se suma. Con paquetes
    familiares (Platino 2, Diamante 3) el precio se paga una sola vez por grupo de stands:
    se reparte en partes iguales entre sus líneas, que comparten `grupo_paquete` (columna
    prevista en docs/04)."""
    total = Decimal("0.00")
    por_id = {s.id: s for s in stands}
    resueltas = []
    for linea in lineas:
        # Los beneficios se cargan explícitamente: en asíncrono no hay carga perezosa.
        paquete = (
            await db.scalar(
                select(Paquete)
                .options(selectinload(Paquete.beneficios))
                .where(Paquete.id == linea.paquete_id)
            )
            if linea.paquete_id
            else None
        )
        resueltas.append((linea, por_id[linea.stand_id], paquete))

    # Índices de línea cubiertos por un paquete familiar, agrupados por paquete.
    familiares: dict[uuid.UUID, list[int]] = {}
    for indice, (_, _, paquete) in enumerate(resueltas):
        if paquete is not None and paquete.stands_incluidos > 1:
            familiares.setdefault(paquete.id, []).append(indice)

    precio_por_indice: dict[int, Decimal] = {}
    grupo_por_indice: dict[int, uuid.UUID] = {}
    for indices in familiares.values():
        paquete = resueltas[indices[0]][2]
        if paquete is None:  # pragma: no cover - solo entran índices con paquete
            continue
        incluidos = max(paquete.stands_incluidos, 1)
        # Se agrupan de «incluidos» en «incluidos»; cada grupo paga el paquete una vez.
        for inicio in range(0, len(indices), incluidos):
            bloque = indices[inicio : inicio + incluidos]
            grupo_id = uuid.uuid4()
            por_linea = (Decimal(paquete.precio) / len(bloque)).quantize(Decimal("0.01"))
            resto = Decimal(paquete.precio) - por_linea * len(bloque)
            for posicion, indice in enumerate(bloque):
                precio_por_indice[indice] = por_linea + (resto if posicion == 0 else Decimal("0"))
                grupo_por_indice[indice] = grupo_id

    for indice, (linea, stand, paquete) in enumerate(resueltas):
        if indice in precio_por_indice:
            precio = precio_por_indice[indice]
            grupo = grupo_por_indice[indice]
        else:
            precio = precio_de_linea(stand, paquete)
            grupo = None
        db.add(
            OperacionStand(
                operacion_id=operacion.id,
                stand_id=stand.id,
                paquete_id=linea.paquete_id,
                grupo_paquete=grupo,
                precio_aplicado=precio,
                beneficios="; ".join(b.texto for b in paquete.beneficios) if paquete else None,
                activo=True,
            )
        )
        total += precio
    await db.flush()
    return total


async def _validar_stands_libres(
    db: AsyncSession, *, evento: Evento, lineas, token_sesion: str | None
) -> list[Stand]:
    stand_ids = [linea.stand_id for linea in lineas]
    if len(set(stand_ids)) != len(stand_ids):
        raise APIError("stand_repetido", "Ha indicado el mismo stand dos veces.", 422)

    stands = await stands_repo.bloquear_para_actualizar(db, stand_ids)
    if len(stands) != len(stand_ids):
        raise error_no_encontrado("Alguno de los stands indicados")
    for stand in stands:
        if stand.evento_id != evento.id:
            raise error_no_encontrado("Alguno de los stands indicados")

    momento = ahora()
    await repository.expirar_retenciones_vencidas(db, momento=momento)
    ajenas = {
        r.stand_id
        for r in await repository.retenciones_activas(db, evento_id=evento.id, momento=momento)
        if r.token_sesion != token_sesion
    }
    ocupados = [
        s.codigo
        for s in stands
        if not s.habilitado or s.estado != EstadoStand.DISPONIBLE or s.id in ajenas
    ]
    if ocupados:
        # Se confirma la caducidad de retenciones vencidas (lo único escrito hasta aquí) y se
        # sueltan los bloqueos de fila. Un rollback expiraría los objetos del llamador, algo
        # problemático en sesiones asíncronas.
        await db.commit()
        raise error_conflicto(
            "stand_reservado",
            "Stand reservado, seleccione otro.",
            {"stands_no_disponibles": ocupados},
        )
    return stands


async def _crear_operacion(db: AsyncSession, **campos) -> Operacion:
    """Crea la operación con un código único, a prueba de reservas simultáneas.

    Dos operaciones creadas a la vez pueden contar lo mismo y generar el mismo código; el
    índice único de `operacion.codigo` lo detecta y aquí se reintenta con un código nuevo
    sobre un savepoint, sin perder la transacción ni los bloqueos de fila ya tomados.
    """
    for intento in range(3):
        operacion = Operacion(codigo=await repository.generar_codigo(db), **campos)
        try:
            async with db.begin_nested():
                db.add(operacion)
                await db.flush()
            return operacion
        except IntegrityError:
            if intento == 2:
                raise error_conflicto(
                    "codigo_operacion_repetido",
                    "No se pudo asignar un código único a la operación. Intente de nuevo.",
                ) from None
    raise AssertionError("inalcanzable")  # pragma: no cover


async def confirmar_reserva(
    db: AsyncSession, *, datos, evento: Evento, actor: Actor, usuario: Usuario | None = None
) -> Operacion:
    """Disponible -> Bloqueado. El bloqueo no vence (docs/07, RF-42)."""
    stands = await _validar_stands_libres(
        db, evento=evento, lineas=datos.stands, token_sesion=datos.token_sesion
    )
    momento = ahora()
    # La operación, sus líneas y el cambio de estado van en la misma transacción. Si el índice
    # único parcial rechaza un stand ya comprometido por una reserva simultánea, todo se
    # deshace y el cliente recibe el conflicto de docs/07, nunca un error interno.
    try:
        operacion = await _crear_operacion(
            db,
            evento_id=evento.id,
            empresa_id=datos.empresa_id,
            ejecutivo_id=datos.ejecutivo_id,
            fase=FaseOperacion.BLOQUEO,
            origen=datos.origen,
            bloqueado_en=momento,
            vence_en=None,  # el bloqueo no vence
        )
        operacion.subtotal = await _asociar_stands(
            db, operacion=operacion, stands=stands, lineas=datos.stands
        )
        operacion.total = operacion.subtotal
        for stand in stands:
            validar_transicion(
                desde=stand.estado,
                hacia=EstadoStand.BLOQUEADO,
                disparador=Disparador.CONFIRMAR_RESERVA,
                actor=actor,
            )
            stand.estado = EstadoStand.BLOQUEADO
            stand.version += 1
        if datos.token_sesion:
            await repository.liberar_retenciones(
                db, token_sesion=datos.token_sesion, momento=momento
            )
        await db.flush()
    except IntegrityError:
        await db.rollback()
        raise error_conflicto("stand_reservado", "Stand reservado, seleccione otro.") from None

    auditoria.anotar(
        db,
        actor=usuario,
        accion="confirmar_reserva",
        entidad="operacion",
        entidad_id=operacion.id,
        despues=operacion,
        evento_id=evento.id,
        motivo=f"origen {datos.origen.value}",
    )
    await db.commit()
    return await _recargar_operacion(db, operacion.id)


async def iniciar_negociacion(
    db: AsyncSession, *, datos, evento: Evento, usuario: Usuario
) -> Operacion:
    """Disponible -> En negociación. Congela el precio (docs/07, RF-44)."""
    ajuste = get_settings()
    momento = ahora()

    # Venta iniciada a menos de 15 días de la feria: solo contado (docs/11 §2.9).
    from app.modules.reservations.pagos_service import fecha_limite_saldo

    limite_saldo = await fecha_limite_saldo(db, evento=evento)
    if datos.forma_pago == "2_cuotas" and limite_saldo and momento.date() > limite_saldo:
        raise APIError(
            "solo_contado",
            "A menos de 15 días de la feria solo se admite el pago al contado.",
            422,
            {"fecha_limite_saldo": limite_saldo.isoformat()},
        )
    if datos.total_ajuste is not None and usuario.rol != Rol.ADMIN:
        raise error_prohibido("Solo el Admin edita el total de una operación.")
    if datos.total_ajuste is not None and not (datos.motivo_ajuste or "").strip():
        raise APIError("motivo_obligatorio", "Editar el total exige indicar el motivo.", 422)

    stands = await _validar_stands_libres(db, evento=evento, lineas=datos.stands, token_sesion=None)
    try:
        operacion = await _crear_operacion(
            db,
            evento_id=evento.id,
            empresa_id=datos.empresa_id,
            ejecutivo_id=datos.ejecutivo_id
            or (usuario.id if usuario.rol == Rol.EJECUTIVO else None),
            fase=FaseOperacion.NEGOCIACION,
            origen=datos.origen,
            forma_pago=datos.forma_pago,
            bloqueado_en=momento,
            precio_congelado_en=momento,
        )
        operacion.subtotal = await _asociar_stands(
            db, operacion=operacion, stands=stands, lineas=datos.stands
        )
        # Precio final congelado: promoción vigente O descuento del ejecutivo, nunca sumados.
        from app.modules.pricing import service as precios

        descuento = Decimal(datos.descuento_pct or 0)
        await precios.validar_descuento_de_ejecutivo(db, usuario=usuario, descuento_pct=descuento)
        codigos = [s.codigo for s in stands]
        promocion = await precios.promocion_vigente_para(
            db, evento_id=evento.id, codigos_stand=codigos
        )
        total, origen_descuento = precios.calcular_precio_final(
            operacion.subtotal, promocion=promocion, descuento_pct=descuento
        )
        operacion.promocion_id = promocion.id if promocion else None

        # Cuotas pactadas (petición del propietario): solo con pago en 2 cuotas.
        # La primera cuota nunca baja del 50 % del total y la fecha comprometida del
        # saldo no puede pasar de la fecha tope configurada (15 días antes de la feria).
        if datos.forma_pago == "2_cuotas":
            if datos.monto_primera_cuota is not None:
                minimo = (Decimal(total) * Decimal("50") / Decimal(100)).quantize(Decimal("0.01"))
                if Decimal(datos.monto_primera_cuota) < minimo:
                    raise APIError(
                        "cuota_insuficiente",
                        "La primera cuota pactada debe ser al menos el 50 % del total.",
                        422,
                        {"minimo": str(minimo)},
                    )
                if Decimal(datos.monto_primera_cuota) > Decimal(total):
                    raise APIError(
                        "cuota_mayor_que_total",
                        "La primera cuota no puede superar el total de la operación.",
                        422,
                        {"total": str(total)},
                    )
                operacion.monto_primera_cuota = Decimal(datos.monto_primera_cuota)
            if datos.fecha_compromiso_saldo is not None:
                from app.modules.reservations.pagos_service import fecha_limite_saldo

                if datos.fecha_compromiso_saldo < momento.date():
                    raise APIError(
                        "fecha_compromiso_pasada",
                        "La fecha comprometida del saldo no puede ser anterior a hoy.",
                        422,
                    )
                limite_saldo = await fecha_limite_saldo(db, evento=evento)
                if limite_saldo and datos.fecha_compromiso_saldo > limite_saldo:
                    raise APIError(
                        "fecha_compromiso_fuera_de_tope",
                        "La fecha comprometida no puede superar la fecha tope del saldo.",
                        422,
                        {"fecha_limite_saldo": limite_saldo.isoformat()},
                    )
                operacion.fecha_compromiso_saldo = datos.fecha_compromiso_saldo
        elif datos.monto_primera_cuota is not None or datos.fecha_compromiso_saldo is not None:
            raise APIError(
                "cuotas_sin_forma_de_pago",
                "El monto de la primera cuota y la fecha del saldo solo aplican "
                "al pago en 2 cuotas.",
                422,
            )
        operacion.descuento_pct = descuento if origen_descuento == "ejecutivo" else Decimal("0.00")
        operacion.total = total
        if datos.total_ajuste is not None:  # solo Admin, con motivo (docs/07)
            operacion.total = Decimal(datos.total_ajuste)
            operacion.motivo_ajuste = datos.motivo_ajuste.strip()
        for stand in stands:
            validar_transicion(
                desde=stand.estado,
                hacia=EstadoStand.NEGOCIACION,
                disparador=Disparador.INICIAR_VENTA,
                actor=_actor_de(usuario),
            )
            stand.estado = EstadoStand.NEGOCIACION
            stand.version += 1
        await db.flush()
    except IntegrityError:
        await db.rollback()
        raise error_conflicto("stand_reservado", "Stand reservado, seleccione otro.") from None

    operacion.vence_en = momento + timedelta(days=ajuste.negociacion_dias)

    # Contacto y cargo de la negociación, opcionales (docs/03 §4): si llegan y la
    # empresa no tiene aún un contacto principal, se crea con estos datos.
    contacto_nombre = (getattr(datos, "contacto_nombre", None) or "").strip()
    if contacto_nombre:
        from sqlalchemy import select as _select

        from app.models.empresas import Contacto

        principales = (
            await db.scalars(
                _select(Contacto).where(
                    Contacto.empresa_id == datos.empresa_id, Contacto.principal.is_(True)
                )
            )
        ).first()
        if principales is None:
            db.add(
                Contacto(
                    empresa_id=datos.empresa_id,
                    nombre=contacto_nombre,
                    cargo=(getattr(datos, "contacto_cargo", None) or "").strip() or None,
                    principal=True,
                )
            )

    auditoria.anotar(
        db,
        actor=usuario,
        accion="iniciar_negociacion",
        entidad="operacion",
        entidad_id=operacion.id,
        despues=operacion,
        evento_id=evento.id,
    )
    await db.commit()
    return await _recargar_operacion(db, operacion.id)


DESTINO_POR_DISPARADOR = {
    Disparador.ELEGIR_PAGO_CHATBOT: EstadoStand.NEGOCIACION,
    Disparador.INICIO_MANUAL: EstadoStand.NEGOCIACION,
    Disparador.LIBERACION: EstadoStand.DISPONIBLE,
    Disparador.CANCELACION: EstadoStand.DISPONIBLE,
    Disparador.PRIMERA_CUOTA: EstadoStand.RESERVADO,
    Disparador.PAGO_COMPLETO: EstadoStand.VENDIDO,
    Disparador.PAGO_SALDO: EstadoStand.VENDIDO,
    Disparador.VENCIMIENTO: EstadoStand.BLOQUEADO,
    Disparador.CANCELACION_CON_DEVOLUCION: EstadoStand.DISPONIBLE,
}


async def aplicar_transicion(
    db: AsyncSession,
    *,
    operacion_id: uuid.UUID,
    disparador: Disparador,
    usuario: Usuario,
    motivo: str | None = None,
    confirmar: bool = True,
) -> Operacion:
    """Aplica cualquier cambio de estado de docs/07 sobre una operación existente.

    Con confirmar=False el cambio queda en la transacción del llamador, que decide cuándo
    confirmar (lo usa el registro de pagos: pago y cambio de estado van juntos).
    """
    ajuste = get_settings()
    momento = ahora()
    operacion = await repository.buscar_operacion(db, operacion_id)
    if operacion is None:
        raise error_no_encontrado("Operación")
    exigir_propiedad(usuario, operacion)

    destino = DESTINO_POR_DISPARADOR.get(disparador)
    if destino is None:
        raise APIError(
            "disparador_no_soportado",
            f"El disparador «{disparador.value}» no se aplica sobre una operación existente.",
            409,
        )

    activos = [linea.stand_id for linea in operacion.stands if linea.activo]
    stands = await stands_repo.bloquear_para_actualizar(db, activos)
    actor = _actor_de(usuario)
    antes = auditoria.instantanea(operacion)

    for stand in stands:
        validar_transicion(
            desde=stand.estado, hacia=destino, disparador=disparador, actor=actor, motivo=motivo
        )
    for stand in stands:
        stand.estado = destino
        stand.version += 1

    if destino == EstadoStand.NEGOCIACION:
        operacion.fase = FaseOperacion.NEGOCIACION
        operacion.vence_en = momento + timedelta(days=ajuste.negociacion_dias)
        operacion.precio_congelado_en = operacion.precio_congelado_en or momento
        operacion.bloqueado_en = operacion.bloqueado_en or momento
    elif destino == EstadoStand.BLOQUEADO:
        operacion.fase = FaseOperacion.EXPIRADA
        operacion.vence_en = None
        operacion.motivo_cierre = motivo or "Negociación vencida"
    elif destino == EstadoStand.RESERVADO:
        operacion.fase = FaseOperacion.RESERVA
        operacion.vence_en = None
    elif destino == EstadoStand.VENDIDO:
        operacion.fase = FaseOperacion.VENTA
        operacion.vence_en = None
    elif destino == EstadoStand.DISPONIBLE:
        operacion.fase = FaseOperacion.CANCELADA
        operacion.vence_en = None
        operacion.motivo_cierre = motivo or disparador.value
        for linea in operacion.stands:
            linea.activo = False

    auditoria.anotar(
        db,
        actor=usuario,
        accion=f"transicion_{disparador.value}",
        entidad="operacion",
        entidad_id=operacion.id,
        antes=antes,
        despues=operacion,
        motivo=motivo,
    )
    if not confirmar:
        return operacion
    await db.commit()
    return await _recargar_operacion(db, operacion.id)


async def extender_negociacion(
    db: AsyncSession, *, operacion_id: uuid.UUID, usuario: Usuario, motivo: str | None = None
) -> Operacion:
    """El ejecutivo extiende una vez; el Admin, las que requiera con motivo (docs/07)."""
    ajuste = get_settings()
    operacion = await repository.buscar_operacion(db, operacion_id)
    if operacion is None:
        raise error_no_encontrado("Operación")
    exigir_propiedad(usuario, operacion)

    if operacion.fase != FaseOperacion.NEGOCIACION:
        raise APIError(
            "no_en_negociacion",
            "Solo se extiende una negociación activa.",
            409,
            {"fase_actual": operacion.fase.value},
        )
    if usuario.rol != Rol.ADMIN:
        if operacion.extensiones >= 1:
            raise error_prohibido("El ejecutivo solo puede extender la negociación una vez.")
    elif not (motivo or "").strip():
        raise APIError(
            "motivo_obligatorio", "El Admin debe indicar el motivo de la extensión.", 422
        )

    # SQLite devuelve fechas sin zona: se normalizan a UTC (mismo criterio que vencida()).
    vence = operacion.vence_en
    if vence is not None and vence.tzinfo is None:
        vence = vence.replace(tzinfo=UTC)
    base = max(vence or ahora(), ahora())
    operacion.vence_en = base + timedelta(days=ajuste.negociacion_dias)
    operacion.extensiones += 1
    auditoria.anotar(
        db,
        actor=usuario,
        accion="extender_negociacion",
        entidad="operacion",
        entidad_id=operacion.id,
        motivo=motivo or "Extensión de la negociación",
    )
    await db.commit()
    return await _recargar_operacion(db, operacion.id)


async def vencer_negociaciones(db: AsyncSession) -> int:
    """En negociación vencida vuelve a Bloqueado. Los bloqueos no vencen (RF-28, RF-42).

    Tarea programada: repetible sin duplicar.
    """
    momento = ahora()
    vencidas = await repository.negociaciones_vencidas(db, momento=momento)
    cuantas = 0
    for operacion in vencidas:
        stands = await stands_repo.bloquear_para_actualizar(
            db, [linea.stand_id for linea in operacion.stands if linea.activo]
        )
        for stand in stands:
            validar_transicion(
                desde=stand.estado,
                hacia=EstadoStand.BLOQUEADO,
                disparador=Disparador.VENCIMIENTO,
                actor=Actor.SISTEMA,
            )
            stand.estado = EstadoStand.BLOQUEADO
            stand.version += 1
        operacion.fase = FaseOperacion.EXPIRADA
        operacion.vence_en = None
        operacion.motivo_cierre = "Negociación vencida"
        auditoria.anotar(
            db,
            actor=None,
            accion="vencimiento_negociacion",
            entidad="operacion",
            entidad_id=operacion.id,
            motivo="Plazo de negociación cumplido",
        )
        cuantas += 1
    await db.commit()
    return cuantas


async def cancelar_negociacion(
    db: AsyncSession, *, operacion_id: uuid.UUID, usuario: Usuario, motivo: str | None
) -> Operacion:
    """En Bloqueado o En negociación cancela el ejecutivo; con pagos, solo el Admin."""
    operacion = await repository.buscar_operacion(db, operacion_id)
    if operacion is None:
        raise error_no_encontrado("Operación")
    disparador = (
        Disparador.CANCELACION_CON_DEVOLUCION
        if operacion.fase in (FaseOperacion.RESERVA, FaseOperacion.VENTA)
        else Disparador.CANCELACION
    )
    return await aplicar_transicion(
        db, operacion_id=operacion_id, disparador=disparador, usuario=usuario, motivo=motivo
    )
