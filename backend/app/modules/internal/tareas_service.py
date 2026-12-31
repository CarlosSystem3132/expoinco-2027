"""Avisos automáticos idempotentes y tareas programadas (RF-28, RF-31, docs/06 «Tareas»).

Cada minuto: vencimientos de negociaciones y retenciones, avisos y cola de correo.
Cada día: cuotas vencidas, respaldo con retención de 14 días, alerta de empresas sin
asignar y análisis del agente del Admin. Todas son repetibles sin duplicar.
"""

import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.models.documentos import Envio
from app.models.empresas import Empresa
from app.models.enums import EstadoEmpresa, EstadoEnvio, FaseOperacion, Rol
from app.models.evento import Evento
from app.models.operaciones import Operacion
from app.models.usuarios import Notificacion, Usuario


async def _notificar_una_vez(
    db: AsyncSession,
    *,
    usuario_id: uuid.UUID,
    tipo: str,
    titulo: str,
    detalle: str,
    recurso: str,
    unico_por_dia: bool = False,
) -> bool:
    """Crea la notificación solo si no existe ya una igual: tareas repetibles sin duplicar."""
    consulta = select(Notificacion).where(
        Notificacion.usuario_id == usuario_id,
        Notificacion.tipo == tipo,
        Notificacion.recurso == recurso,
    )
    if unico_por_dia:
        desde = datetime.now(UTC).replace(hour=0, minute=0, second=0, microsecond=0)
        consulta = consulta.where(Notificacion.creado_en >= desde)
    if await db.scalar(consulta.limit(1)) is not None:
        return False
    db.add(
        Notificacion(
            usuario_id=usuario_id, tipo=tipo, titulo=titulo, detalle=detalle[:500], recurso=recurso
        )
    )
    return True


async def avisos_de_vencimiento(db: AsyncSession, *, evento: Evento) -> dict:
    """Negociación: aviso 24 h antes (configurable) al ejecutivo, una sola vez (docs/07)."""
    ajuste = get_settings()
    horas = ajuste.aviso_vencimiento_horas
    ahora = datetime.now(UTC)
    ventana = ahora + timedelta(hours=horas)
    avisadas = 0
    operaciones = (
        await db.scalars(
            select(Operacion).where(
                Operacion.evento_id == evento.id,
                Operacion.fase == FaseOperacion.NEGOCIACION,
                Operacion.vence_en.is_not(None),
            )
        )
    ).all()
    for operacion in operaciones:
        vence = operacion.vence_en
        if vence is None:
            continue
        if vence.tzinfo is None:
            vence = vence.replace(tzinfo=UTC)
        if ahora < vence <= ventana and operacion.ejecutivo_id:
            creada = await _notificar_una_vez(
                db,
                usuario_id=operacion.ejecutivo_id,
                tipo="aviso_vencimiento",
                titulo="Su negociación está por vencer",
                detalle=(
                    f"La operación {operacion.codigo} vence el "
                    f"{vence.strftime('%d/%m/%Y %H:%M')}. Puede extenderla una vez "
                    f"({ajuste.negociacion_dias} días) o cerrarla."
                ),
                recurso=f"operacion:{operacion.id}",
            )
            if creada:
                avisadas += 1
    await db.commit()
    return {"negociaciones_avisadas": avisadas}


async def _obtener_admin_activo(db: AsyncSession) -> Usuario | None:
    from app.models.enums import EstadoUsuario

    return (
        await db.scalars(
            select(Usuario)
            .where(Usuario.rol == Rol.ADMIN, Usuario.estado == EstadoUsuario.ACTIVO)
            .limit(1)
        )
    ).first()


async def avisos_de_cuotas_vencidas(db: AsyncSession, *, evento: Evento) -> dict:
    """Saldo vencido: alerta diaria al Admin y al ejecutivo; el Admin decide (docs/07)."""
    from app.modules.reservations.pagos_service import saldo_de_operacion

    admin = await _obtener_admin_activo(db)
    alertas = 0
    operaciones = (
        await db.scalars(
            select(Operacion).where(
                Operacion.evento_id == evento.id, Operacion.fase == FaseOperacion.RESERVA
            )
        )
    ).all()
    for operacion in operaciones:
        saldo = await saldo_de_operacion(db, operacion=operacion, evento=evento)
        if not saldo["saldo_vencido"]:
            continue
        detalle = (
            f"Saldo vencido de {saldo['saldo']} USD en la operación {operacion.codigo} "
            f"({operacion.forma_pago or '2_cuotas'}). El Admin decide: no se libera solo."
        )
        if admin is not None and await _notificar_una_vez(
            db,
            usuario_id=admin.id,
            tipo="cuota_vencida",
            titulo="Cuota vencida",
            detalle=detalle,
            recurso=f"operacion:{operacion.id}",
            unico_por_dia=True,
        ):
            alertas += 1
        if operacion.ejecutivo_id and await _notificar_una_vez(
            db,
            usuario_id=operacion.ejecutivo_id,
            tipo="cuota_vencida",
            titulo="Cuota vencida en su cartera",
            detalle=detalle,
            recurso=f"operacion:{operacion.id}",
            unico_por_dia=True,
        ):
            alertas += 1
    await db.commit()
    return {"alertas_de_cuota": alertas}


async def aviso_de_empresas_sin_asignar(db: AsyncSession, *, evento: Evento) -> dict:
    """«Admin puede dejar sin asignar; alerta diaria» (docs/07)."""
    cuantas = int(
        await db.scalar(
            select(func.count())
            .select_from(Empresa)
            .where(
                Empresa.evento_id == evento.id,
                Empresa.estado == EstadoEmpresa.ACTIVA,
                Empresa.propietario_id.is_(None),
            )
        )
        or 0
    )
    if cuantas == 0:
        return {"sin_asignar": 0, "alerta_creada": False}
    admin = await _obtener_admin_activo(db)
    creada = False
    if admin is not None:
        creada = await _notificar_una_vez(
            db,
            usuario_id=admin.id,
            tipo="empresas_sin_asignar",
            titulo="Empresas sin asignar",
            detalle=(
                f"Hay {cuantas} empresa(s) activas sin ejecutivo asignado. "
                "Asígnelas desde el panel."
            ),
            recurso="empresas?sin_asignar=true",
            unico_por_dia=True,
        )
    await db.commit()
    return {"sin_asignar": cuantas, "alerta_creada": creada}


async def procesar_cola_de_correo(db: AsyncSession) -> dict:
    """Reintenta los envíos en cola y avisa al Admin si la cuenta falla (docs/06, RF-30)."""
    from app.core.correo import enviar_por_relay
    from app.modules.outbound.service import INTENTOS_MAXIMOS

    en_cola = (
        await db.scalars(select(Envio).where(Envio.estado == EstadoEnvio.EN_COLA).limit(50))
    ).all()
    enviados, fallidos = 0, 0
    for envio in en_cola:
        if envio.intentos >= INTENTOS_MAXIMOS:
            envio.estado = EstadoEnvio.FALLIDO
            envio.error = envio.error or f"superó los {INTENTOS_MAXIMOS} intentos"
            fallidos += 1
            continue
        resultado = await enviar_por_relay(
            destinatario=envio.destinatario,
            asunto="Documento EXPOINCO 2027",
            cuerpo_texto="Adjuntamos el documento solicitado de EXPOINCO 2027.",
        )
        envio.intentos += 1
        if resultado.ok:
            envio.estado = EstadoEnvio.ENVIADO
            envio.error = None
            enviados += 1
        else:
            envio.estado = EstadoEnvio.FALLIDO
            envio.error = resultado.detalle[:400]
            fallidos += 1
    await db.commit()

    con_error = int(
        await db.scalar(
            select(func.count()).select_from(Envio).where(Envio.estado == EstadoEnvio.FALLIDO)
        )
        or 0
    )
    aviso = False
    if con_error > 0:
        admin = await _obtener_admin_activo(db)
        if admin is not None:
            aviso = await _notificar_una_vez(
                db,
                usuario_id=admin.id,
                tipo="cuenta_envio_con_error",
                titulo="Cuenta de envío con errores",
                detalle=(
                    f"Hay {con_error} envío(s) fallido(s). Revise la cola y la cuenta de envío."
                ),
                recurso="envios",
                unico_por_dia=True,
            )
            await db.commit()
    return {
        "procesados": len(en_cola),
        "enviados": enviados,
        "fallidos": fallidos,
        "aviso_cuenta": aviso,
    }


async def tareas_del_minuto(db: AsyncSession, *, evento: Evento) -> dict:
    """Cada minuto: vencimientos, avisos y cola de correo. Repetible sin duplicar (docs/06)."""
    from app.modules.reservations import service as reservas_service

    vencidas = await reservas_service.vencer_negociaciones(db)
    from app.modules.reservations import repository as reservas_repo

    expiradas = await reservas_repo.expirar_retenciones_vencidas(db, momento=datetime.now(UTC))
    await db.commit()
    avisos = await avisos_de_vencimiento(db, evento=evento)
    cola = await procesar_cola_de_correo(db)
    return {
        "negociaciones_vencidas": vencidas,
        "retenciones_expiradas": expiradas,
        **avisos,
        **cola,
    }


async def tareas_diarias(db: AsyncSession, *, evento: Evento) -> dict:
    """Cada día: cuotas, respaldo con retención, sin asignar y agente del Admin (docs/06)."""
    from app.modules.reports import respaldos_service

    cuotas = await avisos_de_cuotas_vencidas(db, evento=evento)
    sin_asignar = await aviso_de_empresas_sin_asignar(db, evento=evento)
    respaldo = await respaldos_service.generar_respaldo(db, actor=None, evento=evento)
    depuracion = await respaldos_service.depurar_respaldos_antiguos(db, evento_id=evento.id)
    from app.modules.llm_router import admin_agente_service

    agente = await admin_agente_service.analisis_diario(db, evento=evento)
    return {
        **cuotas,
        **sin_asignar,
        "respaldo": {"archivo_id": respaldo["archivo_id"], "nombre": respaldo["nombre"]},
        "retencion_respaldos": depuracion,
        "agente_admin": agente,
    }
