"""Nutrición por correo y recordatorio de WhatsApp, de envío manual (RF-31, docs/09).

El agente propone y prepara a los 7 días sin actividad, máximo 3 envíos; el ejecutivo la
envía manualmente. El texto confirma si conserva su bloqueo (consultándolo al enviar) o,
si fue liberado, invita a elegir otro. Deja de proponerse con venta, descarte, exclusión o
nueva actividad. El recordatorio por WhatsApp lo envía el ejecutivo con el botón; máximo
igual al de correo y nunca a excluidos.
"""

import json
import uuid
from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import APIError, error_no_encontrado, error_prohibido
from app.models.agente import AccionAgente
from app.models.catalogo import Stand
from app.models.empresas import Empresa, Seguimiento
from app.models.enums import EstadoEmpresa, FaseOperacion, Rol
from app.models.evento import Evento
from app.models.operaciones import Operacion, OperacionStand
from app.models.usuarios import Usuario
from app.modules.audit import service as auditoria

DIAS_SIN_ACTIVIDAD = 7
MAX_ENVIOS = 3


async def _actividad_reciente(db: AsyncSession, empresa: Empresa) -> tuple[bool, int | None]:
    """Devuelve (tiene_actividad_reciente, dias_sin_actividad)."""
    momento = datetime.now(UTC)
    ultimo_seguimiento = await db.scalar(
        select(Seguimiento)
        .where(Seguimiento.empresa_id == empresa.id, Seguimiento.oculto.is_(False))
        .order_by(Seguimiento.fecha.desc())
        .limit(1)
    )
    referencias = []
    for operacion in (
        await db.scalars(select(Operacion).where(Operacion.empresa_id == empresa.id))
    ).all():
        creado = operacion.creado_en
        if creado.tzinfo is None:
            creado = creado.replace(tzinfo=UTC)
        referencias.append(creado)
    if ultimo_seguimiento is not None:
        try:
            fecha = datetime.fromisoformat(ultimo_seguimiento.fecha)
            if fecha.tzinfo is None:
                fecha = fecha.replace(tzinfo=UTC)
            referencias.append(fecha)
        except ValueError:
            pass
    if not referencias:
        creado = empresa.creado_en
        if creado.tzinfo is None:
            creado = creado.replace(tzinfo=UTC)
        referencias.append(creado)
    dias = (momento - max(referencias)).days
    return dias < DIAS_SIN_ACTIVIDAD, dias


async def _nutriciones_previas(db: AsyncSession, empresa_id: uuid.UUID) -> int:
    """Envíos realizados de nutrición: el máximo de docs/09 cuenta envíos, no propuestas."""
    return int(
        await db.scalar(
            select(func.count())
            .select_from(AccionAgente)
            .where(
                AccionAgente.codigo_referencia == str(empresa_id),
                AccionAgente.motivo == "nutricion",
                AccionAgente.estado.in_(["ejecutada", "fallida"]),
            )
        )
        or 0
    )


async def _propuesta_pendiente(db: AsyncSession, empresa_id: uuid.UUID) -> AccionAgente | None:
    return await db.scalar(
        select(AccionAgente).where(
            AccionAgente.codigo_referencia == str(empresa_id),
            AccionAgente.motivo == "nutricion",
            AccionAgente.estado == "propuesta",
        )
    )


async def proponer_nutricion(
    db: AsyncSession, *, empresa_id: uuid.UUID, actor: Usuario, evento: Evento
) -> dict:
    """El agente propone la nutrición si corresponde; el ejecutivo la envía manualmente."""
    empresa = await db.get(Empresa, empresa_id)
    if empresa is None:
        raise error_no_encontrado("Empresa")
    if actor.rol != Rol.ADMIN and empresa.propietario_id != actor.id:
        raise error_prohibido("Esta empresa pertenece a otro ejecutivo.")

    # Deja de proponerse con venta, descarte, exclusión o nueva actividad (docs/09).
    if empresa.estado != EstadoEmpresa.ACTIVA:
        return {"propuesta": False, "motivo": "la empresa está descartada"}
    ventas = int(
        await db.scalar(
            select(func.count())
            .select_from(Operacion)
            .where(Operacion.empresa_id == empresa.id, Operacion.fase == FaseOperacion.VENTA)
        )
        or 0
    )
    if ventas:
        return {"propuesta": False, "motivo": "la empresa ya tiene una venta"}
    from app.modules.outbound.service import esta_excluido

    if await esta_excluido(db, correo=empresa.correo, whatsapp=empresa.whatsapp):
        return {"propuesta": False, "motivo": "la empresa está en la lista de exclusión"}
    reciente, dias = await _actividad_reciente(db, empresa)
    if reciente:
        return {"propuesta": False, "motivo": "hay actividad reciente", "dias_sin_actividad": dias}
    pendiente = await _propuesta_pendiente(db, empresa.id)
    if pendiente is not None:
        return {"propuesta": False, "motivo": "ya estaba propuesta", "accion_id": str(pendiente.id)}
    previas = await _nutriciones_previas(db, empresa.id)
    if previas >= MAX_ENVIOS:
        return {"propuesta": False, "motivo": f"ya se propusieron {MAX_ENVIOS} nutriciones"}

    contenido = {
        "motivo": "nutricion",
        "numero": previas + 1,
        "canal": "correo",
        "texto_base": (
            f"Estimados {empresa.razon_social}: su solicitud de stands para EXPOINCO 2027 sigue "
            f"disponible. ¿Desea continuar con su reserva?"
        ),
        "nota": "El ejecutivo la envía manualmente desde su app; nada sale solo.",
    }
    clave = f"nutricion:{empresa.id}:{previas + 1}"
    existente = await db.scalar(
        select(AccionAgente).where(AccionAgente.clave_idempotencia == clave)
    )
    if existente is not None:
        return {"propuesta": False, "motivo": "ya estaba propuesta", "accion_id": str(existente.id)}
    accion = AccionAgente(
        ejecutivo_id=empresa.propietario_id or actor.id,
        tipo="preparar_mensaje",
        codigo_referencia=str(empresa.id),
        motivo="nutricion",
        contenido=json.dumps(contenido, ensure_ascii=False),
        estado="propuesta",
        clave_idempotencia=clave,
    )
    db.add(accion)
    await db.commit()
    return {
        "propuesta": True,
        "accion_id": str(accion.id),
        "numero": previas + 1,
        "dias_sin_actividad": dias,
    }


async def enviar_nutricion(
    db: AsyncSession, *, empresa_id: uuid.UUID, actor: Usuario, evento: Evento
) -> dict:
    """Envío manual de la nutrición por el buzón de EMC (RF-31, RF-59).

    Al enviar se consulta el bloqueo: el texto confirma si lo conserva o, si fue liberado,
    invita a elegir otro stand (docs/09 «Nutrición»)."""
    empresa = await db.get(Empresa, empresa_id)
    if empresa is None:
        raise error_no_encontrado("Empresa")
    if actor.rol != Rol.ADMIN and empresa.propietario_id != actor.id:
        raise error_prohibido("Esta empresa pertenece a otro ejecutivo.")
    if not empresa.correo:
        raise APIError("sin_destinatario", "La empresa no tiene correo registrado.", 422)
    from app.modules.outbound.service import esta_excluido

    if await esta_excluido(db, correo=empresa.correo, whatsapp=empresa.whatsapp):
        raise APIError("destinatario_excluido", "La empresa está excluida: no se le escribe.", 409)
    previas = await _nutriciones_previas(db, empresa.id)
    if previas >= MAX_ENVIOS:
        raise APIError("limite_nutricion", f"Máximo {MAX_ENVIOS} nutriciones por empresa.", 409)

    # Consulta del bloqueo al enviar (docs/09).
    bloqueada = await db.scalar(
        select(Operacion).where(
            Operacion.empresa_id == empresa.id,
            Operacion.fase.in_([FaseOperacion.BLOQUEO, FaseOperacion.NEGOCIACION]),
        )
    )
    if bloqueada is not None:
        codigos = []
        for linea in (
            await db.scalars(
                select(OperacionStand).where(
                    OperacionStand.operacion_id == bloqueada.id, OperacionStand.activo.is_(True)
                )
            )
        ).all():
            stand = await db.get(Stand, linea.stand_id)
            if stand:
                codigos.append(stand.codigo)
        estado_texto = (
            f"Su bloqueo de los stands {', '.join(codigos)} "
            f"(código {bloqueada.codigo}) sigue vigente."
        )
    else:
        estado_texto = (
            "Su bloqueo anterior fue liberado, pero puede elegir otro stand disponible en el plano."
        )
    cuerpo = (
        f"Estimados {empresa.razon_social}:\n\n"
        f"Le escribimos de EXPOINCO 2027. {estado_texto} "
        "¿Desea continuar con su reserva? Responda este correo y le atendemos.\n\n"
        "Atentamente,\nEMC Producciones · ventas@expoinmobiliariayconstruccion.com"
    )

    from app.core.correo import enviar_por_relay
    from app.models.documentos import Envio
    from app.models.enums import EstadoEnvio

    envio = Envio(
        evento_id=evento.id,
        empresa_id=empresa.id,
        tipo="nutricion",
        destinatario=empresa.correo,
        estado=EstadoEnvio.EN_COLA,
        intentos=0,
    )
    db.add(envio)
    await db.flush()
    resultado = await enviar_por_relay(
        destinatario=empresa.correo,
        asunto="Su reserva en EXPOINCO 2027 sigue disponible",
        cuerpo_texto=cuerpo,
    )
    envio.intentos = 1
    envio.estado = EstadoEnvio.ENVIADO if resultado.ok else EstadoEnvio.FALLIDO
    envio.error = None if resultado.ok else resultado.detalle[:400]

    # Registro de la acción enviada para el conteo del máximo de 3.
    clave = f"nutricion:{empresa.id}:enviada:{previas + 1}"
    db.add(
        AccionAgente(
            ejecutivo_id=empresa.propietario_id or actor.id,
            tipo="enviar_correo",
            codigo_referencia=str(empresa.id),
            motivo="nutricion",
            contenido=json.dumps(
                {"motivo": "nutricion", "numero": previas + 1}, ensure_ascii=False
            ),
            estado="ejecutada" if resultado.ok else "fallida",
            clave_idempotencia=clave,
        )
    )
    auditoria.anotar(
        db,
        actor=actor,
        accion="enviar_nutricion",
        entidad="empresa",
        entidad_id=empresa.id,
        despues={"estado_envio": envio.estado.value, "numero": previas + 1},
        evento_id=evento.id,
    )
    await db.commit()
    return {
        "enviado": resultado.ok,
        "estado": envio.estado.value,
        "numero": previas + 1,
        "bloqueo_vigente": bloqueada is not None,
    }


async def preparar_recordatorio_whatsapp(
    db: AsyncSession, *, empresa_id: uuid.UUID, actor: Usuario, evento: Evento
) -> dict:
    """El agente prepara el texto; el ejecutivo lo envía con el botón que abre WhatsApp.

    Máximo igual al de correo (3) y nunca a excluidos (docs/09 «Recordatorio por WhatsApp»)."""
    empresa = await db.get(Empresa, empresa_id)
    if empresa is None:
        raise error_no_encontrado("Empresa")
    if actor.rol != Rol.ADMIN and empresa.propietario_id != actor.id:
        raise error_prohibido("Esta empresa pertenece a otro ejecutivo.")
    if not empresa.whatsapp:
        raise APIError("sin_whatsapp", "La empresa no tiene WhatsApp registrado.", 422)
    from app.modules.outbound.service import esta_excluido

    if await esta_excluido(db, correo=empresa.correo, whatsapp=empresa.whatsapp):
        raise APIError("destinatario_excluido", "La empresa está excluida: no se le escribe.", 409)
    previos = int(
        await db.scalar(
            select(func.count())
            .select_from(AccionAgente)
            .where(
                AccionAgente.codigo_referencia == str(empresa.id),
                AccionAgente.contenido.like('%"recordatorio_whatsapp"%'),
            )
        )
        or 0
    )
    if previos >= MAX_ENVIOS:
        raise APIError(
            "limite_recordatorio", f"Máximo {MAX_ENVIOS} recordatorios por empresa.", 409
        )

    texto = (
        f"Hola, le escribimos de EXPOINCO 2027. Su solicitud de stands sigue disponible. "
        f"¿Podemos ayudarle a continuar con su reserva? — "
        f"{actor.nombre or 'ejecutivo'} · EMC Producciones"
    )
    clave = f"recordatorio_wa:{empresa.id}:{previos + 1}"
    db.add(
        AccionAgente(
            ejecutivo_id=empresa.propietario_id or actor.id,
            tipo="preparar_mensaje",
            codigo_referencia=str(empresa.id),
            motivo="recordatorio_whatsapp",
            contenido=json.dumps(
                {"motivo": "recordatorio_whatsapp", "texto": texto, "numero": previos + 1},
                ensure_ascii=False,
            ),
            estado="propuesta",
            clave_idempotencia=clave,
        )
    )
    await db.commit()
    from app.modules.reservations.web_service import enlace_whatsapp

    return {
        "texto": texto,
        "whatsapp_url": enlace_whatsapp(empresa.whatsapp, texto),
        "numero": previos + 1,
        "nota": "Envíelo usted con el botón: nunca sale solo ni a excluidos.",
    }
