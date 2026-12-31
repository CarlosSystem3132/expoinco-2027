"""Reglas, estrategia y acciones del agente del ejecutivo (docs/08, RF-33, RF-58, RF-60).

El agente corre en la app; la API pone el catálogo cerrado, la idempotencia (RNF-11) y las
listas base SIN IA (docs/11 §8: «La lista base de acciones se genera sin IA»). Toda acción
nace propuesta; el ejecutivo la aplica manualmente. Una acción no se ejecuta dos veces.
"""

import json
import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import APIError, error_no_encontrado, error_prohibido
from app.models.agente import AccionAgente, PerfilIA
from app.models.empresas import Empresa, Seguimiento
from app.models.enums import EstadoEmpresa, FaseOperacion, Rol
from app.models.evento import Configuracion, Evento
from app.models.operaciones import Operacion
from app.models.usuarios import Usuario
from app.modules.audit import service as auditoria

#: Catálogo cerrado de acciones de docs/08. La IA solo puede proponer de esta lista.
CATALOGO_ACCIONES = {
    "crear_tarea",
    "preparar_mensaje",
    "generar_documento",
    "enviar_correo",
    "programar_seguimiento",
    "avisar_ejecutivo",
    "sugerir_liberacion",
    "proponer_estrategia",
}

#: Tipos que el nivel «Automático» puede dejar aprobados (docs/08: solo tareas y avisos).
ACCIONES_AUTOMATICAS = {"crear_tarea", "avisar_ejecutivo"}

NIVELES = {"sugerir", "preparar", "automatico"}

#: Días sin avance para proponer liberación o nueva estrategia (revisión de cartera).
DIAS_SIN_AVANCE = 7
#: Nutrición: a los 7 días y como máximo 3 propuestas (docs/11 §2.8).
DIAS_NUTRICION = 7
MAX_NUTRICIONES = 3

CLAVE_PROVEEDORES = "ia_proveedores"
PROVEEDORES_POR_DEFECTO = {
    "permitidos": ["gemini", "groq", "openrouter"],
    "tiempo_max_respuesta_s": 20,
    "tope_llamadas_diarias_ejecutivo": 20,
    "tope_llamadas_diarias_admin": 15,
}


# ------------------------------------------------------------------ perfil IA (RF-33)


async def ver_perfil(db: AsyncSession, *, usuario: Usuario) -> list[PerfilIA]:
    return list(
        (
            await db.scalars(
                select(PerfilIA).where(PerfilIA.ejecutivo_id == usuario.id).order_by(PerfilIA.tipo)
            )
        ).all()
    )


async def guardar_perfil(
    db: AsyncSession, *, tipo: str, contenido: dict, actor: Usuario
) -> PerfilIA:
    """Reglas, conocimientos, estrategia y planes propios: privados y sincronizados (RF-33)."""
    if tipo not in ("estrategia", "regla", "conocimiento", "plan", "tarea"):
        raise APIError(
            "tipo_invalido",
            "El tipo es estrategia, regla, conocimiento, plan o tarea (docs/04).",
            422,
        )
    registro = await db.scalar(
        select(PerfilIA).where(PerfilIA.ejecutivo_id == actor.id, PerfilIA.tipo == tipo).limit(1)
    )
    texto = json.dumps(contenido, ensure_ascii=False)
    if registro is None:
        registro = PerfilIA(
            ejecutivo_id=actor.id, tipo=tipo, contenido=texto, estado="activo", version=1
        )
        db.add(registro)
    else:
        registro.contenido = texto
        registro.version += 1
    await db.commit()
    return registro


async def nivel_de_autonomia(db: AsyncSession, *, usuario: Usuario) -> str:
    registro = await db.scalar(
        select(PerfilIA)
        .where(PerfilIA.ejecutivo_id == usuario.id, PerfilIA.tipo == "estrategia")
        .limit(1)
    )
    if registro is None:
        return "preparar"
    try:
        datos = json.loads(registro.contenido)
    except json.JSONDecodeError:
        return "preparar"
    nivel = datos.get("nivel_autonomia", "preparar")
    return nivel if nivel in NIVELES else "preparar"


# ------------------------------------------------------------- acciones del agente


def _estado_inicial(nivel: str, tipo: str) -> str:
    """Sugerir: solo mostrar · Preparar (defecto): propuesta · Automático: tareas y avisos
    quedan aprobados; el resto sigue propuesto (docs/08 «Niveles»)."""
    if nivel == "automatico" and tipo in ACCIONES_AUTOMATICAS:
        return "aprobada"
    return "propuesta"


async def _crear_accion(
    db: AsyncSession,
    *,
    ejecutivo: Usuario,
    tipo: str,
    empresa_id: uuid.UUID | None,
    contenido: dict,
    clave: str,
    evento_id: uuid.UUID | None,
) -> AccionAgente | None:
    """Crea la acción si su clave de idempotencia no existe ya (RNF-11). Devuelve None si
    ya estaba preparada: nunca se duplica."""
    if tipo not in CATALOGO_ACCIONES:
        raise APIError(
            "accion_fuera_de_catalogo",
            f"«{tipo}» no está en el catálogo cerrado de acciones (docs/08).",
            422,
            {"catalogo": sorted(CATALOGO_ACCIONES)},
        )
    existente = await db.scalar(
        select(AccionAgente).where(AccionAgente.clave_idempotencia == clave)
    )
    if existente is not None:
        return None
    nivel = await nivel_de_autonomia(db, usuario=ejecutivo)
    contenido = dict(contenido)
    if nivel == "sugerir":
        contenido["solo_informativa"] = True
    # docs/04: la acción guarda «código de empresa u operación» en codigo_referencia.
    referencia = str(empresa_id) if empresa_id else contenido.get("operacion_id")
    accion = AccionAgente(
        ejecutivo_id=ejecutivo.id,
        tipo=tipo,
        codigo_referencia=referencia,
        motivo=contenido.get("motivo"),
        contenido=json.dumps(contenido, ensure_ascii=False),
        estado=_estado_inicial(nivel, tipo),
        clave_idempotencia=clave,
    )
    db.add(accion)
    await db.flush()
    auditoria.anotar(
        db,
        actor=ejecutivo,
        accion="preparar_accion_agente",
        entidad="accion_agente",
        entidad_id=accion.id,
        despues={"tipo": tipo, "estado": accion.estado},
        evento_id=evento_id,
    )
    return accion


async def preparar_estrategia_empresa(
    db: AsyncSession, *, empresa_id: uuid.UUID, actor: Usuario, evento: Evento
) -> dict:
    """Lista base de acciones para una empresa nueva, SIN IA (RF-58, docs/11 §8, docs/08).

    «Estrategia por empresa nueva: enviar invitación, contactar, programar seguimiento.»
    Idempotente por empresa y tipo: pedirla dos veces no duplica nada.
    """
    empresa = await db.get(Empresa, empresa_id)
    if empresa is None:
        raise error_no_encontrado("Empresa")
    if actor.rol != Rol.ADMIN and empresa.propietario_id != actor.id:
        raise error_prohibido("Esta empresa pertenece a otro ejecutivo.")
    ejecutivo = (
        actor if actor.rol == Rol.EJECUTIVO else await db.get(Usuario, empresa.propietario_id)
    )
    if ejecutivo is None:
        raise APIError("sin_ejecutivo", "La empresa no tiene ejecutivo asignado.", 422)

    base: list[tuple[str, dict, str]] = [
        (
            "preparar_mensaje",
            {
                "canal": "correo",
                "plantilla": "invitacion",
                "motivo": "empresa nueva sin seguimiento",
            },
            f"estrategia:{empresa.id}:invitacion",
        ),
        (
            "crear_tarea",
            {"tarea": "Contactar a la empresa", "motivo": "presentación inicial"},
            f"estrategia:{empresa.id}:contactar",
        ),
        (
            "programar_seguimiento",
            {"en_dias": 2, "motivo": "primer contacto"},
            f"estrategia:{empresa.id}:seguimiento",
        ),
    ]
    creadas = []
    for tipo, contenido, clave in base:
        accion = await _crear_accion(
            db,
            ejecutivo=ejecutivo,
            tipo=tipo,
            empresa_id=empresa.id,
            contenido=contenido,
            clave=clave,
            evento_id=evento.id,
        )
        if accion is not None:
            creadas.append(accion)
    await db.commit()
    return {
        "empresa_id": str(empresa.id),
        "acciones_preparadas": [_resumen(a) for a in creadas],
        "nota": "Lista base generada sin IA; el ejecutivo aplica cada acción manualmente.",
    }


def _resumen(accion: AccionAgente) -> dict:
    return {
        "id": str(accion.id),
        "tipo": accion.tipo,
        "codigo_referencia": accion.codigo_referencia,
        "estado": accion.estado,
        "contenido": json.loads(accion.contenido or "{}"),
    }


async def revisar_cartera(db: AsyncSession, *, actor: Usuario, evento: Evento) -> dict:
    """El agente revisa el seguimiento y deja preparada la acción que corresponde (RF-60).

    Tabla de docs/08, determinista y sin IA:

    | Situación | Acción preparada |
    | Nueva, sin seguimiento | Invitación lista para enviar |
    | No continuó la reserva | Nutrición, propuesta u otra acción de seguimiento |
    | Negociación por vencer o 2.ª cuota pendiente | Recordatorio |
    | Stand bloqueado sin avance | Liberar o nueva estrategia |
    """
    if actor.rol != Rol.EJECUTIVO:
        raise error_prohibido("La revisión de cartera la ejecuta cada ejecutivo sobre la suya.")
    from app.core.security import ahora

    momento = ahora()
    hoy = momento.date().isoformat()
    empresas = (
        await db.scalars(
            select(Empresa).where(
                Empresa.evento_id == evento.id,
                Empresa.propietario_id == actor.id,
                Empresa.estado == EstadoEmpresa.ACTIVA,
            )
        )
    ).all()
    preparadas: list[dict] = []

    for empresa in empresas:
        seguimientos = (
            await db.scalars(
                select(Seguimiento)
                .where(Seguimiento.empresa_id == empresa.id, Seguimiento.oculto.is_(False))
                .order_by(Seguimiento.fecha.desc())
            )
        ).all()
        operaciones = (
            await db.scalars(
                select(Operacion)
                .where(Operacion.empresa_id == empresa.id)
                .order_by(Operacion.creado_en.desc())
            )
        ).all()
        ultima = seguimientos[0] if seguimientos else None
        dias_sin_seguimiento = None
        if ultima is not None:
            try:
                fecha_ultima = datetime.fromisoformat(ultima.fecha)
                if fecha_ultima.tzinfo is None:
                    fecha_ultima = fecha_ultima.replace(tzinfo=UTC)
                dias_sin_seguimiento = (momento - fecha_ultima).days
            except ValueError:
                dias_sin_seguimiento = None

        accion_tipo = None
        contenido: dict = {}
        if not seguimientos and not operaciones:
            accion_tipo = "preparar_mensaje"
            contenido = {
                "canal": "correo",
                "plantilla": "invitacion",
                "motivo": "nueva, sin seguimiento",
            }
        else:
            negociacion = next(
                (o for o in operaciones if o.fase == FaseOperacion.NEGOCIACION), None
            )
            bloqueo = next((o for o in operaciones if o.fase == FaseOperacion.BLOQUEO), None)
            reserva = next((o for o in operaciones if o.fase == FaseOperacion.RESERVA), None)
            if negociacion is not None and negociacion.vence_en is not None:
                vence = negociacion.vence_en
                if vence.tzinfo is None:
                    vence = vence.replace(tzinfo=UTC)
                if vence - momento <= timedelta(days=1):
                    accion_tipo = "preparar_mensaje"
                    contenido = {
                        "canal": "whatsapp",
                        "motivo": "negociación por vencer: recordatorio",
                    }
            elif reserva is not None:
                from app.modules.reservations.pagos_service import saldo_de_operacion

                saldo = await saldo_de_operacion(db, operacion=reserva, evento=evento)
                if saldo["saldo"] > 0:
                    accion_tipo = "preparar_mensaje"
                    contenido = {
                        "canal": "correo",
                        "motivo": "2.ª cuota pendiente: recordatorio de saldo",
                    }
            if (
                accion_tipo is None
                and bloqueo is not None
                and dias_sin_seguimiento is not None
                and dias_sin_seguimiento >= DIAS_SIN_AVANCE
            ):
                accion_tipo = "sugerir_liberacion"
                contenido = {
                    "motivo": (
                        f"stand bloqueado {dias_sin_seguimiento} días sin avance: "
                        "libere o cambie la estrategia"
                    ),
                    "operacion_id": str(bloqueo.id),
                }
            if (
                accion_tipo is None
                and dias_sin_seguimiento is not None
                and dias_sin_seguimiento >= DIAS_NUTRICION
            ):
                nutriciones = int(
                    await db.scalar(
                        select(__import__("sqlalchemy").func.count())
                        .select_from(AccionAgente)
                        .where(
                            AccionAgente.codigo_referencia == str(empresa.id),
                            AccionAgente.tipo == "preparar_mensaje",
                            AccionAgente.contenido.like('%"nutricion"%'),
                        )
                    )
                    or 0
                )
                if nutriciones < MAX_NUTRICIONES:
                    accion_tipo = "preparar_mensaje"
                    contenido = {
                        "canal": "correo",
                        "motivo": "nutricion",
                        "numero": nutriciones + 1,
                    }
        if accion_tipo is None:
            continue
        accion = await _crear_accion(
            db,
            ejecutivo=actor,
            tipo=accion_tipo,
            empresa_id=empresa.id,
            contenido=contenido,
            clave=f"rev:{hoy}:{empresa.id}:{accion_tipo}",
            evento_id=evento.id,
        )
        if accion is not None:
            preparadas.append(_resumen(accion))
    await db.commit()
    return {"empresas_revisadas": len(empresas), "acciones_preparadas": preparadas, "fecha": hoy}


async def bandeja(
    db: AsyncSession, *, usuario: Usuario, estado: str | None = None, limite: int = 100
) -> list[AccionAgente]:
    consulta = (
        select(AccionAgente)
        .where(AccionAgente.ejecutivo_id == usuario.id)
        .order_by(AccionAgente.creado_en.desc())
        .limit(min(limite, 300))
    )
    if estado:
        consulta = consulta.where(AccionAgente.estado == estado)
    return list((await db.scalars(consulta)).all())


async def cambiar_estado_accion(
    db: AsyncSession,
    *,
    accion_id: uuid.UUID,
    nuevo: str,
    actor: Usuario,
    resultado: str | None = None,
) -> AccionAgente:
    """aprobar → ejecutada o descartar, con idempotencia: una acción no se ejecuta dos veces."""
    accion = await db.get(AccionAgente, accion_id)
    if accion is None:
        raise error_no_encontrado("Acción")
    if accion.ejecutivo_id != actor.id and actor.rol != Rol.ADMIN:
        raise error_prohibido("Esta acción pertenece a otro ejecutivo.")
    transiciones = {
        "aprobar": ("propuesta", "aprobada"),
        "descartar": (("propuesta", "aprobada"), "descartada"),
        "ejecutada": ("aprobada", "ejecutada"),
        "fallida": ("aprobada", "fallida"),  # estado contemplado en docs/04
    }
    if nuevo not in transiciones:
        raise APIError("estado_invalido", "Use aprobar, descartar, ejecutada o fallida.", 422)
    origen, destino = transiciones[nuevo]
    permitidos = origen if isinstance(origen, tuple) else (origen,)
    if accion.estado not in permitidos:
        raise APIError(
            "transicion_invalida",
            f"La acción está «{accion.estado}»: no puede pasar a «{destino}».",
            409,
        )
    if nuevo == "ejecutada" and accion.ejecutada_en is not None:
        # RNF-11: una acción no se ejecuta dos veces.
        raise APIError("ya_ejecutada", "Esta acción ya fue ejecutada.", 409)
    accion.estado = destino
    if nuevo == "ejecutada":
        from app.core.security import ahora

        accion.ejecutada_en = ahora()
        accion.resultado = (resultado or "")[:2000] or None
    auditoria.anotar(
        db,
        actor=actor,
        accion=f"accion_{nuevo}",
        entidad="accion_agente",
        entidad_id=accion.id,
        despues={"estado": destino},
    )
    await db.commit()
    return accion


# --------------------------------------------------- proveedores permitidos (RF-10)


async def proveedores_permitidos(db: AsyncSession) -> dict:
    registro = await db.scalar(
        select(Configuracion).where(Configuracion.clave == CLAVE_PROVEEDORES)
    )
    valores = dict(PROVEEDORES_POR_DEFECTO)
    if registro is not None and isinstance(registro.valor, dict):
        valores.update({k: v for k, v in registro.valor.items() if v not in (None, "", [])})
    return valores


async def guardar_proveedores(
    db: AsyncSession, *, datos, actor: Usuario, evento_id: uuid.UUID
) -> dict:
    """El Admin define qué proveedores de IA se permiten y sus límites (RF-10, docs/08)."""
    if actor.rol != Rol.ADMIN:
        raise error_prohibido("Solo el Admin define los proveedores permitidos.")
    valores = await proveedores_permitidos(db)
    cambios = datos.model_dump(exclude_unset=True)
    if "permitidos" in cambios:
        validos = {"gemini", "groq", "openrouter"}
        invalidos = set(cambios["permitidos"]) - validos
        if invalidos:
            raise APIError(
                "proveedor_invalido",
                "Los proveedores iniciales son gemini, groq y openrouter (docs/08).",
                422,
                {"invalidos": sorted(invalidos)},
            )
    valores.update({k: v for k, v in cambios.items() if v not in (None, "", [])})
    registro = await db.scalar(
        select(Configuracion).where(Configuracion.clave == CLAVE_PROVEEDORES)
    )
    if registro is None:
        db.add(
            Configuracion(clave=CLAVE_PROVEEDORES, valor=valores, version=1, evento_id=evento_id)
        )
    else:
        registro.valor = valores
        registro.version += 1
    auditoria.anotar(
        db,
        actor=actor,
        accion="definir_proveedores_ia",
        entidad="configuracion",
        despues=valores,
        evento_id=evento_id,
    )
    await db.commit()
    return valores
