"""Agente de supervisión del Admin (docs/08, RF-38, RF-39, RF-43, RF-12).

Corre en la API. Cada área produce propuestas deterministas con métricas en SQL; si hay
cupo y claves de IA, el enrutador puede mejorar la redacción, y si no, todo sigue
funcionando con reglas (criterio de B5). La IA devuelve un plan en JSON que se valida
contra el catálogo cerrado antes de mostrarse.

Nunca cambia precios o estados de stands, registra o anula pagos, cancela ventas ni bloquea
usuarios. Recibe cifras agregadas y códigos: nunca conversaciones completas.
"""

import json
import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import APIError, error_no_encontrado, error_prohibido
from app.models.agente import PropuestaAdmin
from app.models.catalogo import FAQ, Stand
from app.models.documentos import Envio
from app.models.empresas import Empresa, Seguimiento
from app.models.enums import (
    EstadoEmpresa,
    EstadoEnvio,
    EstadoStand,
    EstadoUsuario,
    FaseOperacion,
    Rol,
)
from app.models.evento import Evento
from app.models.operaciones import Operacion
from app.models.usuarios import Notificacion, Usuario
from app.modules.audit import service as auditoria

AREAS = ("resumen_diario", "cartera", "cobros", "inventario", "chat_web", "envios", "ejecutivos")

#: Niveles del agente del Admin (docs/08): Sugerir · Preparar (defecto) · Automático
#: (solo alertas, tareas y resumen diario).
NIVELES = {"sugerir", "preparar", "automatico"}
CLAVE_CONFIG = "agente_admin"
CONFIG_POR_DEFECTO = {"nivel": "preparar", "hora_analisis": "07:00", "cupo_diario": 15}

#: Empresas estancadas: sin seguimiento ni avance en estos días (área cartera).
DIAS_ESTANCADA = 15
#: Bloqueos sin avance que se sugiere revisar (RF-43).
DIAS_BLOQUEO_SIN_AVANCE = 15


async def configuracion(db: AsyncSession) -> dict:
    from app.models.evento import Configuracion

    registro = await db.scalar(select(Configuracion).where(Configuracion.clave == CLAVE_CONFIG))
    valores = dict(CONFIG_POR_DEFECTO)
    if registro is not None and isinstance(registro.valor, dict):
        valores.update({k: v for k, v in registro.valor.items() if v not in (None, "")})
    return valores


async def guardar_configuracion(
    db: AsyncSession, *, datos, actor: Usuario, evento_id: uuid.UUID
) -> dict:
    if actor.rol != Rol.ADMIN:
        raise error_prohibido("Solo el Admin configura su agente.")
    from app.models.evento import Configuracion

    valores = await configuracion(db)
    cambios = datos.model_dump(exclude_unset=True)
    if "nivel" in cambios and cambios["nivel"] not in NIVELES:
        raise APIError("nivel_invalido", "El nivel es sugerir, preparar o automatico.", 422)
    valores.update({k: v for k, v in cambios.items() if v not in (None, "")})
    registro = await db.scalar(select(Configuracion).where(Configuracion.clave == CLAVE_CONFIG))
    if registro is None:
        db.add(Configuracion(clave=CLAVE_CONFIG, valor=valores, version=1, evento_id=evento_id))
    else:
        registro.valor = valores
        registro.version += 1
    auditoria.anotar(
        db,
        actor=actor,
        accion="configurar_agente_admin",
        entidad="configuracion",
        despues=valores,
        evento_id=evento_id,
    )
    await db.commit()
    return valores


# ------------------------------------------------------- generación de propuestas


async def _propuesta_idempotente(
    db: AsyncSession, *, area: str, motivo: str, contenido: dict, datos_usados: dict, clave: str
) -> PropuestaAdmin | None:
    existente = await db.scalar(
        select(PropuestaAdmin).where(PropuestaAdmin.clave_idempotencia == clave)
    )
    if existente is not None:
        return None
    propuesta = PropuestaAdmin(
        area=area,
        motivo=motivo,
        datos_usados=json.dumps(datos_usados, ensure_ascii=False)[:4000],
        contenido=json.dumps(contenido, ensure_ascii=False),
        estado="propuesta",
        clave_idempotencia=clave,
    )
    db.add(propuesta)
    await db.flush()
    return propuesta


async def generar_propuestas(
    db: AsyncSession, *, area: str, evento: Evento, manual: bool = False
) -> list[dict]:
    """Genera las propuestas de un área con métricas en SQL. Sin IA siempre funciona."""
    if area not in AREAS:
        raise APIError("area_invalida", f"Las áreas son: {', '.join(AREAS)}.", 422)
    from app.core.security import ahora

    momento = ahora()
    hoy = momento.date().isoformat()
    creadas: list[PropuestaAdmin] = []

    if area == "resumen_diario":
        from app.modules.reports.service import indicadores_inicio

        datos = await indicadores_inicio(db, evento=evento)
        alertas_activas = [a for a in datos["alertas"] if a["contador"] > 0]
        prioridades = sorted(alertas_activas, key=lambda a: a["contador"], reverse=True)[:3]
        propuesta = await _propuesta_idempotente(
            db,
            area=area,
            motivo="Resumen diario con ventas, ocupación, alertas y 3 prioridades",
            contenido={
                "tipo": "solo_informa",
                "ventas": datos["ventas"],
                "ocupacion_pct": datos["stands"]["ocupacion_pct"],
                "alertas": alertas_activas,
                "prioridades": prioridades,
            },
            datos_usados={"fecha": hoy, "origen": "SQL sin IA"},
            clave=f"admin:resumen:{hoy}",
        )
        if propuesta:
            creadas.append(propuesta)

    elif area == "cartera":
        hace_15 = momento - timedelta(days=DIAS_ESTANCADA)
        sin_asignar = (
            await db.scalars(
                select(Empresa).where(
                    Empresa.evento_id == evento.id,
                    Empresa.estado == EstadoEmpresa.ACTIVA,
                    Empresa.propietario_id.is_(None),
                )
            )
        ).all()
        if sin_asignar:
            propuesta = await _propuesta_idempotente(
                db,
                area=area,
                motivo=f"{len(sin_asignar)} empresa(s) sin asignar: conviene repartirlas",
                contenido={
                    "tipo": "reasignar",
                    "accion": "repartir_por_equidad",
                    "empresas": [str(e.id) for e in sin_asignar],
                },
                datos_usados={"cuantas": len(sin_asignar), "origen": "SQL"},
                clave=f"admin:cartera:sin_asignar:{hoy}",
            )
            if propuesta:
                creadas.append(propuesta)
        # Empresas estancadas: con dueño pero sin seguimiento reciente.
        estancadas = []
        activas = (
            await db.scalars(
                select(Empresa).where(
                    Empresa.evento_id == evento.id,
                    Empresa.estado == EstadoEmpresa.ACTIVA,
                    Empresa.propietario_id.is_not(None),
                )
            )
        ).all()
        for empresa in activas:
            ultimo = await db.scalar(
                select(Seguimiento)
                .where(Seguimiento.empresa_id == empresa.id, Seguimiento.oculto.is_(False))
                .order_by(Seguimiento.fecha.desc())
                .limit(1)
            )
            if ultimo is None:
                if empresa.creado_en.replace(tzinfo=UTC) < hace_15:
                    estancadas.append(empresa)
            else:
                try:
                    fecha = datetime.fromisoformat(ultimo.fecha)
                    if fecha.tzinfo is None:
                        fecha = fecha.replace(tzinfo=UTC)
                    if fecha < hace_15:
                        estancadas.append(empresa)
                except ValueError:
                    pass
        if estancadas:
            propuesta = await _propuesta_idempotente(
                db,
                area=area,
                motivo=f"{len(estancadas)} empresa(s) estancadas hace más de {DIAS_ESTANCADA} días",
                contenido={
                    "tipo": "tarea",
                    "descripcion": (
                        "Revisar cartera estancada y proponer nueva estrategia a cada ejecutivo"
                    ),
                    "empresas": [str(e.id) for e in estancadas],
                },
                datos_usados={"cuantas": len(estancadas), "origen": "SQL"},
                clave=f"admin:cartera:estancadas:{hoy}",
            )
            if propuesta:
                creadas.append(propuesta)
        # RF-43: stands bloqueados sin avance → sugerir liberar o nueva estrategia.
        bloqueos_viejos = []
        hace_bloqueo = momento - timedelta(days=DIAS_BLOQUEO_SIN_AVANCE)
        for operacion in (
            await db.scalars(
                select(Operacion).where(
                    Operacion.evento_id == evento.id, Operacion.fase == FaseOperacion.BLOQUEO
                )
            )
        ).all():
            creado = operacion.creado_en
            if creado.tzinfo is None:
                creado = creado.replace(tzinfo=UTC)
            if creado < hace_bloqueo:
                bloqueos_viejos.append(operacion)
        if bloqueos_viejos:
            propuesta = await _propuesta_idempotente(
                db,
                area=area,
                motivo=(
                    f"{len(bloqueos_viejos)} bloqueo(s) sin avance desde hace más de "
                    f"{DIAS_BLOQUEO_SIN_AVANCE} días"
                ),
                contenido={
                    "tipo": "sugerir_liberacion",
                    "operaciones": [o.codigo for o in bloqueos_viejos],
                    "nota": (
                        "El agente solo sugiere: liberar o cambiar el estado lo hace "
                        "el ejecutivo o el Admin."
                    ),
                },
                datos_usados={"cuantos": len(bloqueos_viejos), "origen": "SQL"},
                clave=f"admin:cartera:bloqueos:{hoy}",
            )
            if propuesta:
                creadas.append(propuesta)

    elif area == "cobros":
        from app.modules.reservations.pagos_service import saldo_de_operacion

        vencidas = []
        for operacion in (
            await db.scalars(
                select(Operacion).where(
                    Operacion.evento_id == evento.id, Operacion.fase == FaseOperacion.RESERVA
                )
            )
        ).all():
            saldo = await saldo_de_operacion(db, operacion=operacion, evento=evento)
            if saldo["saldo_vencido"]:
                vencidas.append((operacion, saldo))
        if vencidas:
            propuesta = await _propuesta_idempotente(
                db,
                area=area,
                motivo=f"{len(vencidas)} cuota(s) vencida(s): corresponde avisar",
                contenido={
                    "tipo": "notificacion",
                    "descripcion": "Avisar a los ejecutivos con cuotas vencidas",
                    "operaciones": [o.codigo for o, _ in vencidas],
                    "borrador_aviso": (
                        "Estimado ejecutivo, su empresa tiene el saldo vencido. "
                        "Revise y gestione el cobro."
                    ),
                },
                datos_usados={"cuantas": len(vencidas), "origen": "SQL"},
                clave=f"admin:cobros:{hoy}",
            )
            if propuesta:
                creadas.append(propuesta)

    elif area == "inventario":
        # Zonas con poca salida: mayoría de disponibles en un sector.
        stands = (
            await db.scalars(
                select(Stand).where(Stand.evento_id == evento.id, Stand.habilitado.is_(True))
            )
        ).all()
        por_sector: dict[str, list] = {}
        for stand in stands:
            por_sector.setdefault(stand.sector, []).append(stand)
        flojos = [
            {
                "sector": sector,
                "disponibles": sum(1 for s in lista if s.estado == EstadoStand.DISPONIBLE),
                "total": len(lista),
            }
            for sector, lista in por_sector.items()
            if lista
            and sum(1 for s in lista if s.estado == EstadoStand.DISPONIBLE) / len(lista) >= 0.7
        ]
        if flojos:
            propuesta = await _propuesta_idempotente(
                db,
                area=area,
                motivo=f"{len(flojos)} sector(es) con poca salida: conviene una promoción",
                contenido={
                    "tipo": "borrador_promocion",
                    "nombre_sugerido": "Promoción de sector",
                    "sectores": [f["sector"] for f in flojos],
                    "nota": "El borrador se crea INACTIVO: el Admin lo revisa y publica si quiere.",
                },
                datos_usados={"sectores": flojos, "origen": "SQL"},
                clave=f"admin:inventario:{hoy}",
            )
            if propuesta:
                creadas.append(propuesta)

    elif area == "chat_web":
        from app.models.documentos import ChatWeb

        derivados = int(
            await db.scalar(
                select(func.count()).select_from(ChatWeb).where(ChatWeb.derivada.is_(True))
            )
            or 0
        )
        if derivados > 0:
            propuesta = await _propuesta_idempotente(
                db,
                area=area,
                motivo=f"{derivados} chat(s) web derivados sin respuesta: conviene ampliar las FAQ",
                contenido={
                    "tipo": "redactar_faq",
                    "borrador": {
                        "pregunta": "Consulta frecuente detectada en el chat",
                        "respuesta": "Respuesta por redactar por el Admin.",
                        "palabras_clave": "consulta,frecuente",
                    },
                    "nota": "Al aprobarse, la FAQ se publica y el chat la usa de inmediato.",
                },
                datos_usados={"chats_derivados": derivados, "origen": "SQL"},
                clave=f"admin:chat_web:{hoy}",
            )
            if propuesta:
                creadas.append(propuesta)

    elif area == "envios":
        fallidos = int(
            await db.scalar(
                select(func.count()).select_from(Envio).where(Envio.estado == EstadoEnvio.FALLIDO)
            )
            or 0
        )
        if fallidos > 0:
            propuesta = await _propuesta_idempotente(
                db,
                area=area,
                motivo=f"{fallidos} envío(s) fallidos repetidos: conviene revisar la cuenta",
                contenido={
                    "tipo": "tarea",
                    "descripcion": "Revisar la cuenta de envío y reintentar los fallidos",
                    "fallidos": fallidos,
                },
                datos_usados={"fallidos": fallidos, "origen": "SQL"},
                clave=f"admin:envios:{hoy}",
            )
            if propuesta:
                creadas.append(propuesta)

    elif area == "ejecutivos":
        ejecutivos = (
            await db.scalars(
                select(Usuario).where(
                    Usuario.rol == Rol.EJECUTIVO, Usuario.estado == EstadoUsuario.ACTIVO
                )
            )
        ).all()
        ventas = (
            await db.scalars(
                select(Operacion).where(
                    Operacion.evento_id == evento.id, Operacion.fase == FaseOperacion.VENTA
                )
            )
        ).all()
        sin_ventas = [e for e in ejecutivos if not any(o.ejecutivo_id == e.id for o in ventas)]
        if sin_ventas:
            propuesta = await _propuesta_idempotente(
                db,
                area=area,
                motivo=(
                    f"{len(sin_ventas)} ejecutivo(s) sin ventas cerradas: conviene un comunicado"
                ),
                contenido={
                    "tipo": "comunicado",
                    "titulo": "Impulso comercial de la semana",
                    "detalle": (
                        "Recordatorio: revisen su cartera y las acciones preparadas por su agente."
                    ),
                    "destinatarios": [str(e.id) for e in sin_ventas],
                },
                datos_usados={"sin_ventas": len(sin_ventas), "origen": "SQL"},
                clave=f"admin:ejecutivos:{hoy}",
            )
            if propuesta:
                creadas.append(propuesta)

    await db.commit()

    # Con cupo y claves, la IA puede mejorar la redacción del resumen; sin cupo, todo sigue
    # con lo anterior (criterio de B5). Solo cifras agregadas y códigos, nunca datos personales.
    if creadas and area == "resumen_diario":
        from app.core import ia

        plan = await ia.generar_json(
            db,
            sistema=(
                "Redacta en español un resumen breve para el administrador de una feria. "
                "No inventes cifras."
            ),
            usuario=json.dumps(
                [{"area": p.area, "motivo": p.motivo} for p in creadas], ensure_ascii=False
            ),
            disparador="diario" if not manual else "manual",
        )
        if plan is not None:
            for propuesta in creadas:
                contenido = json.loads(propuesta.contenido)
                contenido["redaccion_ia"] = plan
                propuesta.contenido = json.dumps(contenido, ensure_ascii=False)
            await db.commit()

    return [
        {"id": str(p.id), "area": p.area, "motivo": p.motivo, "estado": p.estado} for p in creadas
    ]


async def analisis_diario(db: AsyncSession, *, evento: Evento) -> dict:
    """Una vez al día: genera propuestas de todas las áreas (tarea programada, docs/06)."""
    total = 0
    for area in AREAS:
        total += len(await generar_propuestas(db, area=area, evento=evento))
    return {"propuestas_generadas": total}


# ------------------------------------------------------------------- bandeja (RF-39)


async def bandeja(db: AsyncSession, *, estado: str | None = None, limite: int = 100) -> list[dict]:
    consulta = (
        select(PropuestaAdmin).order_by(PropuestaAdmin.creado_en.desc()).limit(min(limite, 300))
    )
    if estado:
        consulta = consulta.where(PropuestaAdmin.estado == estado)
    propuestas = list((await db.scalars(consulta)).all())
    return [
        {
            "id": str(p.id),
            "area": p.area,
            "motivo": p.motivo,
            "datos_usados": p.datos_usados,
            "contenido": json.loads(p.contenido or "{}"),
            "estado": p.estado,
            "resultado": p.resultado,
            "creado_en": p.creado_en,
        }
        for p in propuestas
    ]


async def resolver_propuesta(
    db: AsyncSession,
    *,
    propuesta_id: uuid.UUID,
    accion: str,
    actor: Usuario,
    edicion: dict | None,
    evento: Evento,
) -> dict:
    """Aprobar (con su efecto), editar o descartar, con auditoría (RF-39, docs/08)."""
    if actor.rol != Rol.ADMIN:
        raise error_prohibido("Solo el Admin resuelve las propuestas de su agente.")
    propuesta = await db.get(PropuestaAdmin, propuesta_id)
    if propuesta is None:
        raise error_no_encontrado("Propuesta")
    if propuesta.estado != "propuesta":
        raise APIError("ya_resuelta", f"La propuesta ya está «{propuesta.estado}».", 409)

    if accion == "descartar":
        propuesta.estado = "descartada"
        propuesta.resuelta_por = actor.id
        propuesta.resuelta_en = datetime.now(UTC)
        propuesta.resultado = "Descartada por el Admin"
    elif accion == "editar":
        if not edicion:
            raise APIError("edicion_vacia", "Indique el contenido editado.", 422)
        contenido = json.loads(propuesta.contenido or "{}")
        contenido.update(edicion)
        propuesta.contenido = json.dumps(contenido, ensure_ascii=False)
        propuesta.resultado = "Editada por el Admin; sigue pendiente de aprobación"
    elif accion == "aprobar":
        resultado = await _aplicar_efecto(db, propuesta=propuesta, actor=actor, evento=evento)
        propuesta.estado = "aprobada"
        propuesta.resuelta_por = actor.id
        propuesta.resuelta_en = datetime.now(UTC)
        propuesta.resultado = resultado
    else:
        raise APIError("accion_invalida", "Use aprobar, editar o descartar.", 422)

    auditoria.anotar(
        db,
        actor=actor,
        accion=f"propuesta_{accion}",
        entidad="propuesta_admin",
        entidad_id=propuesta.id,
        despues={"estado": propuesta.estado, "resultado": propuesta.resultado},
        evento_id=evento.id,
    )
    await db.commit()
    return {"id": str(propuesta.id), "estado": propuesta.estado, "resultado": propuesta.resultado}


async def _aplicar_efecto(
    db: AsyncSession, *, propuesta: PropuestaAdmin, actor: Usuario, evento: Evento
) -> str:
    """Efectos de aprobar según el área (tabla de docs/08). Nunca toca precios ni estados de
    stands, no registra pagos, no cancela ventas ni bloquea usuarios."""
    contenido = json.loads(propuesta.contenido or "{}")
    tipo = contenido.get("tipo")

    if tipo == "solo_informa":
        return "Resumen diario publicado en la bandeja: solo informa."

    if tipo == "reasignar" and contenido.get("accion") == "repartir_por_equidad":
        from app.modules.assignment import service as asignacion

        movidas = 0
        for empresa_id in contenido.get("empresas", []):
            empresa = await db.get(Empresa, uuid.UUID(empresa_id))
            if empresa is None or empresa.propietario_id is not None:
                continue
            elegido = await asignacion.elegir_ejecutivo(db, evento_id=evento.id)
            if elegido is not None:
                empresa.propietario_id = elegido.id
                movidas += 1
        return f"Cartera repartida por equidad: {movidas} empresa(s) reasignadas."

    if tipo == "notificacion":
        for usuario_id in (
            await db.scalars(
                select(Usuario.id).where(
                    Usuario.rol == Rol.EJECUTIVO, Usuario.estado == EstadoUsuario.ACTIVO
                )
            )
        ).all():
            db.add(
                Notificacion(
                    usuario_id=usuario_id,
                    tipo="cobros",
                    titulo="Cuotas vencidas por gestionar",
                    detalle=contenido.get(
                        "borrador_aviso", "Revise los saldos vencidos de su cartera."
                    ),
                )
            )
        return "Aviso de cobros enviado como notificación a los ejecutivos activos."

    if tipo == "borrador_promocion":
        from app.models.catalogo import Promocion

        promocion = Promocion(
            evento_id=evento.id,
            nombre=contenido.get("nombre_sugerido", "Promoción sugerida"),
            tipo="porcentaje",
            valor=Decimal("5.00"),
            detalle=f"Sectores: {', '.join(contenido.get('sectores', []))}",
            activa=False,  # borrador INACTIVO: el Admin decide publicarla (docs/08)
        )
        db.add(promocion)
        return f"Borrador de promoción «{promocion.nombre}» creado INACTIVO."

    if tipo == "redactar_faq":
        borrador = contenido.get("borrador", {})
        faq = FAQ(
            evento_id=evento.id,
            pregunta=borrador.get("pregunta", "Consulta frecuente"),
            respuesta=borrador.get("respuesta", "Respuesta pendiente."),
            palabras_clave=borrador.get("palabras_clave"),
            activa=True,
        )
        db.add(faq)
        return f"FAQ «{faq.pregunta}» publicada: el chat web ya la usa."

    if tipo == "tarea":
        db.add(
            Notificacion(
                usuario_id=actor.id,
                tipo="tarea_agente",
                titulo=f"Tarea del agente · área {propuesta.area}",
                detalle=contenido.get("descripcion", "Tarea creada al aprobar la propuesta."),
            )
        )
        return "Tarea creada como notificación para el Admin."

    if tipo == "comunicado":
        from app.modules.notifications import service as notificaciones_service

        class _Datos:
            titulo = contenido.get("titulo", "Comunicado")
            detalle = contenido.get("detalle", "")
            destino = "todos"

        resultado = await notificaciones_service.crear_comunicado(db, datos=_Datos(), actor=actor)
        return f"Comunicado enviado a {resultado['destinatarios']} ejecutivo(s)."

    if tipo == "sugerir_liberacion":
        return (
            "Sugerencia registrada: los bloqueos señalados se revisan con su ejecutivo. "
            "El agente nunca libera stands (docs/08)."
        )

    return "Propuesta aprobada."
