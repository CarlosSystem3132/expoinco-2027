"""Retenciones y operaciones sobre stands (docs/07, docs/05 §1, RF-14, RF-42, RF-51).

Reglas que este servicio hace cumplir:

- Ningún stand se compromete dos veces: bloqueo de fila más índices únicos parciales.
- La retención dura lo configurado y no es un estado del stand.
- El bloqueo no vence nunca; solo lo cambia el ejecutivo asignado o el Admin.
- El precio y la promoción se congelan al iniciar la negociación.
- Cada cambio deja un evento de auditoría en la misma transacción.
"""
import uuid
from datetime import timedelta
from decimal import Decimal

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.errors import APIError, error_conflicto, error_no_encontrado, error_prohibido
from app.core.security import ahora
from app.models.catalogo import Paquete, Stand
from app.models.enums import EstadoStand, FaseOperacion, Rol
from app.models.evento import Evento
from app.models.operaciones import Operacion, OperacionStand, Retencion
from app.models.usuarios import Usuario
from app.modules.audit import service as auditoria
from app.modules.reservations import repository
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
        await db.rollback()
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
                    evento_id=evento.id, stand_id=stand.id, token_sesion=token_sesion,
                    vence_en=vence, activa=True,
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
    total = Decimal("0.00")
    por_id = {s.id: s for s in stands}
    for linea in lineas:
        stand = por_id[linea.stand_id]
        paquete = await db.get(Paquete, linea.paquete_id) if linea.paquete_id else None
        precio = precio_de_linea(stand, paquete)
        db.add(
            OperacionStand(
                operacion_id=operacion.id,
                stand_id=stand.id,
                paquete_id=linea.paquete_id,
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
        await db.rollback()
        raise error_conflicto(
            "stand_reservado",
            "Stand reservado, seleccione otro.",
            {"stands_no_disponibles": ocupados},
        )
    return stands


async def confirmar_reserva(
    db: AsyncSession, *, datos, evento: Evento, actor: Actor, usuario: Usuario | None = None
) -> Operacion:
    """Disponible -> Bloqueado. El bloqueo no vence (docs/07, RF-42)."""
    stands = await _validar_stands_libres(
        db, evento=evento, lineas=datos.stands, token_sesion=datos.token_sesion
    )
    momento = ahora()
    operacion = Operacion(
        evento_id=evento.id,
        codigo=await repository.generar_codigo(db),
        empresa_id=datos.empresa_id,
        ejecutivo_id=datos.ejecutivo_id,
        fase=FaseOperacion.BLOQUEO,
        origen=datos.origen,
        bloqueado_en=momento,
        vence_en=None,  # el bloqueo no vence
    )
    db.add(operacion)
    await db.flush()
    operacion.subtotal = await _asociar_stands(
        db, operacion=operacion, stands=stands, lineas=datos.stands
    )
    operacion.total = operacion.subtotal

    try:
        for stand in stands:
            validar_transicion(
                desde=stand.estado, hacia=EstadoStand.BLOQUEADO,
                disparador=Disparador.CONFIRMAR_RESERVA, actor=actor,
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
        db, actor=usuario, accion="confirmar_reserva", entidad="operacion",
        entidad_id=operacion.id, despues=operacion, evento_id=evento.id,
        motivo=f"origen {datos.origen.value}",
    )
    await db.commit()
    return await repository.buscar_operacion(db, operacion.id)


async def iniciar_negociacion(
    db: AsyncSession, *, datos, evento: Evento, usuario: Usuario
) -> Operacion:
    """Disponible -> En negociación. Congela el precio (docs/07, RF-44)."""
    ajuste = get_settings()
    momento = ahora()

    stands = await _validar_stands_libres(db, evento=evento, lineas=datos.stands, token_sesion=None)
    operacion = Operacion(
        evento_id=evento.id,
        codigo=await repository.generar_codigo(db),
        empresa_id=datos.empresa_id,
        ejecutivo_id=datos.ejecutivo_id or (usuario.id if usuario.rol == Rol.EJECUTIVO else None),
        fase=FaseOperacion.NEGOCIACION,
        origen=datos.origen,
        forma_pago=datos.forma_pago,
        bloqueado_en=momento,
        precio_congelado_en=momento,
    )
    db.add(operacion)
    await db.flush()
    operacion.subtotal = await _asociar_stands(
        db, operacion=operacion, stands=stands, lineas=datos.stands
    )
    operacion.total = operacion.subtotal

    try:
        for stand in stands:
            validar_transicion(
                desde=stand.estado, hacia=EstadoStand.NEGOCIACION,
                disparador=Disparador.INICIAR_VENTA, actor=_actor_de(usuario),
            )
            stand.estado = EstadoStand.NEGOCIACION
            stand.version += 1
        await db.flush()
    except IntegrityError:
        await db.rollback()
        raise error_conflicto("stand_reservado", "Stand reservado, seleccione otro.") from None

    operacion.vence_en = momento + timedelta(days=ajuste.negociacion_dias)
    auditoria.anotar(
        db, actor=usuario, accion="iniciar_negociacion", entidad="operacion",
        entidad_id=operacion.id, despues=operacion, evento_id=evento.id,
    )
    await db.commit()
    return await repository.buscar_operacion(db, operacion.id)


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
    db: AsyncSession, *, operacion_id: uuid.UUID, disparador: Disparador,
    usuario: Usuario, motivo: str | None = None,
) -> Operacion:
    """Aplica cualquier cambio de estado de docs/07 sobre una operación existente."""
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
        db, actor=usuario, accion=f"transicion_{disparador.value}", entidad="operacion",
        entidad_id=operacion.id, antes=antes, despues=operacion, motivo=motivo,
    )
    await db.commit()
    return await repository.buscar_operacion(db, operacion_id)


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
            "no_en_negociacion", "Solo se extiende una negociación activa.", 409,
            {"fase_actual": operacion.fase.value},
        )
    if usuario.rol != Rol.ADMIN:
        if operacion.extensiones >= 1:
            raise error_prohibido("El ejecutivo solo puede extender la negociación una vez.")
    elif not (motivo or "").strip():
        raise APIError(
            "motivo_obligatorio", "El Admin debe indicar el motivo de la extensión.", 422
        )

    base = max(operacion.vence_en or ahora(), ahora())
    operacion.vence_en = base + timedelta(days=ajuste.negociacion_dias)
    operacion.extensiones += 1
    auditoria.anotar(
        db, actor=usuario, accion="extender_negociacion", entidad="operacion",
        entidad_id=operacion.id, motivo=motivo or "Extensión de la negociación",
    )
    await db.commit()
    return await repository.buscar_operacion(db, operacion_id)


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
                desde=stand.estado, hacia=EstadoStand.BLOQUEADO,
                disparador=Disparador.VENCIMIENTO, actor=Actor.SISTEMA,
            )
            stand.estado = EstadoStand.BLOQUEADO
            stand.version += 1
        operacion.fase = FaseOperacion.EXPIRADA
        operacion.vence_en = None
        operacion.motivo_cierre = "Negociación vencida"
        auditoria.anotar(
            db, actor=None, accion="vencimiento_negociacion", entidad="operacion",
            entidad_id=operacion.id, motivo="Plazo de negociación cumplido",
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
