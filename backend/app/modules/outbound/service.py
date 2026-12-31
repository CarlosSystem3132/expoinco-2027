"""Correos salientes: exclusiones, cuenta de envío y registro de envíos (RF-07, RF-30).

Reglas de docs/09 «Correo» e «Invitación»:

- Todo correo sale del buzón `ventas@`, nunca del correo del ejecutivo (RF-59).
- Se registra cada envío y su error; se avisa al ejecutivo. 3 intentos.
- Topes diarios, calentamiento, exclusión y enlace de baja.
- La contraseña del buzón y los topes diarios los registra el Admin y quedan cifrados:
  se escriben y no se vuelven a mostrar.
- Crear o importar empresas NO envía correos (RF-57): solo hay envío manual.
"""

import uuid
from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.cifrado import cifrar, descifrar
from app.core.correo import REMITENTE_EMC, enviar_por_relay
from app.core.errors import APIError, error_conflicto, error_no_encontrado
from app.core.telefonos import normalizar_whatsapp
from app.models.documentos import Envio, Exclusion
from app.models.empresas import Empresa
from app.models.enums import EstadoEnvio, Rol
from app.models.evento import Configuracion, Evento
from app.models.usuarios import Notificacion, Usuario
from app.modules.audit import service as auditoria

#: Intentos por envío antes de marcarlo fallido (docs/09).
INTENTOS_MAXIMOS = 3

CLAVE_CONFIG_CORREO = "correo"


async def configuracion_correo(db: AsyncSession) -> dict:
    registro = await db.scalar(
        select(Configuracion).where(Configuracion.clave == CLAVE_CONFIG_CORREO)
    )
    return registro.valor if registro and isinstance(registro.valor, dict) else {}


async def guardar_cuenta_correo(
    db: AsyncSession, *, datos, actor: Usuario, evento_id: uuid.UUID
) -> dict:
    """Registra la contraseña del buzón y sus topes, cifrados (Admin). No se devuelve nunca."""
    if actor.rol != Rol.ADMIN:
        from app.core.errors import error_prohibido

        raise error_prohibido("Solo el Admin configura la cuenta de envío.")
    actual = await configuracion_correo(db)
    valores = dict(actual)
    if datos.password_buzon is not None:
        # Cifrada en el servidor: se escribe y no se vuelve a mostrar (docs/09, docs/14 §4).
        valores["password_buzon_cifrada"] = cifrar(datos.password_buzon)
    if datos.tope_diario is not None:
        if datos.tope_diario < 1:
            raise APIError("tope_invalido", "El tope diario debe ser al menos 1.", 422)
        valores["tope_diario"] = datos.tope_diario
    if datos.calentamiento_diario is not None:
        if datos.calentamiento_diario < 1:
            raise APIError("tope_invalido", "El calentamiento diario debe ser al menos 1.", 422)
        valores["calentamiento_diario"] = datos.calentamiento_diario
    if datos.calentamiento_activo is not None:
        valores["calentamiento_activo"] = datos.calentamiento_activo

    registro = await db.scalar(
        select(Configuracion).where(Configuracion.clave == CLAVE_CONFIG_CORREO)
    )
    if registro is None:
        db.add(
            Configuracion(clave=CLAVE_CONFIG_CORREO, valor=valores, version=1, evento_id=evento_id)
        )
    else:
        registro.valor = valores
        registro.version += 1
    auditoria.anotar(
        db,
        actor=actor,
        accion="configurar_cuenta_correo",
        entidad="configuracion",
        despues={k: ("[cifrada]" if "cifrada" in k else v) for k, v in valores.items()},
        evento_id=evento_id,
    )
    await db.commit()
    return await estado_cuenta_correo(db)


async def estado_cuenta_correo(db: AsyncSession) -> dict:
    """Estado visible: la contraseña NUNCA se devuelve, solo si está definida."""
    valores = await configuracion_correo(db)
    enviados_hoy = await envios_de_hoy(db)
    return {
        "buzon": REMITENTE_EMC,
        "password_definida": bool(valores.get("password_buzon_cifrada")),
        "tope_diario": valores.get("tope_diario"),
        "calentamiento_diario": valores.get("calentamiento_diario"),
        "calentamiento_activo": valores.get("calentamiento_activo", False),
        "enviados_hoy": enviados_hoy,
        "limite_efectivo_hoy": await limite_de_hoy(db),
    }


async def envios_de_hoy(db: AsyncSession) -> int:
    desde = datetime.now(UTC).replace(hour=0, minute=0, second=0, microsecond=0)
    return int(
        await db.scalar(
            select(func.count())
            .select_from(Envio)
            .where(Envio.creado_en >= desde, Envio.estado == EstadoEnvio.ENVIADO)
        )
        or 0
    )


async def limite_de_hoy(db: AsyncSession) -> int | None:
    """Tope diario con calentamiento: min(tope, calentamiento por días de uso) si está activo."""
    valores = await configuracion_correo(db)
    tope = valores.get("tope_diario")
    if tope is None:
        return None
    if not valores.get("calentamiento_activo"):
        return int(tope)
    primer_envio = await db.scalar(select(func.min(Envio.creado_en)))
    if primer_envio is None:
        dias = 1
    else:
        if primer_envio.tzinfo is None:
            primer_envio = primer_envio.replace(tzinfo=UTC)
        dias = max((datetime.now(UTC) - primer_envio).days + 1, 1)
    calentamiento = int(valores.get("calentamiento_diario") or tope)
    return int(min(int(tope), calentamiento * dias))


# ----------------------------------------------------------------------- exclusiones


async def crear_exclusion(db: AsyncSession, *, datos, actor: Usuario) -> Exclusion:
    if actor.rol != Rol.ADMIN:
        from app.core.errors import error_prohibido

        raise error_prohibido("Solo el Admin gestiona las exclusiones.")
    tipo = datos.tipo
    valor = datos.valor.strip().lower() if tipo in ("correo", "dominio") else datos.valor.strip()
    if tipo == "telefono":
        valor = normalizar_whatsapp(valor)
    if tipo not in ("correo", "dominio", "telefono"):
        raise APIError("tipo_invalido", "El tipo debe ser correo, dominio o telefono.", 422)
    existente = await db.scalar(
        select(Exclusion).where(Exclusion.tipo == tipo, Exclusion.valor == valor)
    )
    if existente is not None:
        raise error_conflicto("exclusion_duplicada", "Ese valor ya está en la lista de exclusión.")
    exclusion = Exclusion(tipo=tipo, valor=valor, motivo=datos.motivo)
    db.add(exclusion)
    await db.flush()
    auditoria.anotar(
        db,
        actor=actor,
        accion="crear_exclusion",
        entidad="exclusion",
        entidad_id=exclusion.id,
        despues=exclusion,
    )
    await db.commit()
    return exclusion


async def listar_exclusiones(db: AsyncSession) -> list[Exclusion]:
    return list((await db.scalars(select(Exclusion).order_by(Exclusion.creado_en.desc()))).all())


async def eliminar_exclusion(db: AsyncSession, *, exclusion_id: uuid.UUID, actor: Usuario) -> None:
    if actor.rol != Rol.ADMIN:
        from app.core.errors import error_prohibido

        raise error_prohibido("Solo el Admin gestiona las exclusiones.")
    exclusion = await db.get(Exclusion, exclusion_id)
    if exclusion is None:
        raise error_no_encontrado("Exclusión")
    await db.delete(exclusion)
    auditoria.anotar(
        db,
        actor=actor,
        accion="eliminar_exclusion",
        entidad="exclusion",
        entidad_id=exclusion_id,
        antes={"tipo": exclusion.tipo, "valor": exclusion.valor},
    )
    await db.commit()


async def esta_excluido(
    db: AsyncSession, *, correo: str | None, whatsapp: str | None = None
) -> bool:
    """Correo exacto, dominio completo o teléfono en la lista de exclusión (RF-07)."""
    correo_norm = (correo or "").strip().lower()
    dominio = correo_norm.split("@", 1)[1] if "@" in correo_norm else None
    condiciones = []
    if correo_norm:
        condiciones.append((Exclusion.tipo == "correo") & (Exclusion.valor == correo_norm))
    if dominio:
        condiciones.append((Exclusion.tipo == "dominio") & (Exclusion.valor == dominio))
    whatsapp_norm = None
    if whatsapp:
        try:
            whatsapp_norm = normalizar_whatsapp(whatsapp)
        except Exception:
            whatsapp_norm = whatsapp.strip()
        condiciones.append((Exclusion.tipo == "telefono") & (Exclusion.valor == whatsapp_norm))
    if not condiciones:
        return False
    from sqlalchemy import or_

    return bool(await db.scalar(select(Exclusion.id).where(or_(*condiciones)).limit(1)))


async def registrar_baja(
    db: AsyncSession, *, correo: str, motivo: str = "Baja solicitada por el destinatario"
) -> Exclusion:
    """Enlace de baja: el correo queda excluido de todo envío futuro (docs/09)."""
    exclusion = Exclusion(tipo="correo", valor=correo.strip().lower(), motivo=motivo)
    db.add(exclusion)
    await db.flush()
    return exclusion


# --------------------------------------------------------------------------- envíos


async def _avisar_ejecutivo(
    db: AsyncSession, *, ejecutivo_id: uuid.UUID | None, titulo: str, detalle: str
) -> None:
    """«Se registra cada envío y su error; se avisa al ejecutivo» (docs/09)."""
    if ejecutivo_id is None:
        return
    db.add(
        Notificacion(
            usuario_id=ejecutivo_id, tipo="envio_correo", titulo=titulo, detalle=detalle[:500]
        )
    )


async def _intentar_envio(
    db: AsyncSession,
    *,
    envio: Envio,
    destinatario: str,
    asunto: str,
    cuerpo: str,
    adjunto: tuple[str, str, bytes] | None = None,
) -> Envio:
    """Hasta 3 intentos por el relay. El estado y el error quedan siempre registrados."""
    resultado = None
    for intento in range(1, INTENTOS_MAXIMOS + 1):
        envio.intentos = intento
        resultado = await enviar_por_relay(
            destinatario=destinatario,
            asunto=asunto,
            cuerpo_texto=cuerpo,
            adjunto_nombre=adjunto[0] if adjunto else None,
            adjunto_mime=adjunto[1] if adjunto else None,
            adjunto_bytes=adjunto[2] if adjunto else None,
        )
        if resultado.ok:
            envio.estado = EstadoEnvio.ENVIADO
            envio.error = None
            break
        envio.error = resultado.detalle[:400]
    else:
        envio.estado = EstadoEnvio.FALLIDO
    await db.flush()
    return envio


async def _validar_envio(db: AsyncSession, *, destinatario: str, empresa: Empresa | None) -> None:
    if await esta_excluido(db, correo=destinatario, whatsapp=empresa.whatsapp if empresa else None):
        raise APIError(
            "destinatario_excluido",
            "El destinatario está en la lista de exclusión: no se le envía nada (RF-07).",
            409,
        )
    limite = await limite_de_hoy(db)
    if limite is not None and await envios_de_hoy(db) >= limite:
        raise APIError(
            "tope_diario_alcanzado",
            "Se alcanzó el tope diario de envíos del buzón de EMC. Intente mañana.",
            429,
            {"limite": limite},
        )


async def enviar_documento_por_correo(
    db: AsyncSession,
    *,
    documento_id: uuid.UUID,
    destinatario: str | None,
    asunto: str | None,
    actor: Usuario,
    evento: Evento,
) -> Envio:
    """Envío manual de un documento PDF por el buzón de EMC, con registro (RF-21, RF-30)."""
    from app.core.almacenamiento import leer_archivo
    from app.modules.documents import repository as documentos_repo

    documento = await documentos_repo.buscar_documento(db, documento_id)
    if documento is None:
        raise error_no_encontrado("Documento")
    empresa = await db.get(Empresa, documento.empresa_id)
    if empresa is None:
        raise error_no_encontrado("Empresa")
    if actor.rol != Rol.ADMIN and empresa.propietario_id != actor.id:
        from app.core.errors import error_prohibido

        raise error_prohibido("Este documento pertenece a otro ejecutivo.")

    para = (destinatario or empresa.correo or "").strip()
    if not para:
        raise APIError("sin_destinatario", "La empresa no tiene correo registrado.", 422)
    await _validar_envio(db, destinatario=para, empresa=empresa)

    from app.models.documentos import Archivo

    archivo = await db.get(Archivo, documento.archivo_id) if documento.archivo_id else None
    contenido = await leer_archivo(archivo) if archivo else b""
    nombre_archivo = archivo.nombre if archivo else "documento.pdf"

    envio = Envio(
        evento_id=evento.id,
        empresa_id=empresa.id,
        tipo="documento",
        destinatario=para,
        documento_id=documento.id,
        estado=EstadoEnvio.EN_COLA,
        intentos=0,
    )
    db.add(envio)
    await db.flush()

    asunto_final = asunto or "Documento EXPOINCO 2027"
    cuerpo = (
        f"Estimados {empresa.razon_social}:\n\n"
        "Adjuntamos el documento solicitado de EXPOINCO 2027.\n\n"
        f"Atentamente,\nEMC Producciones · {REMITENTE_EMC}\n\n"
        "Si no desea recibir más correos, responda a este mensaje con la palabra BAJA."
    )
    await _intentar_envio(
        db,
        envio=envio,
        destinatario=para,
        asunto=asunto_final,
        cuerpo=cuerpo,
        adjunto=(nombre_archivo, "application/pdf", contenido) if contenido else None,
    )
    ejecutivo_id = empresa.propietario_id or (actor.id if actor.rol == Rol.EJECUTIVO else None)
    estado_texto = "enviado" if envio.estado == EstadoEnvio.ENVIADO else f"fallido ({envio.error})"
    await _avisar_ejecutivo(
        db,
        ejecutivo_id=ejecutivo_id,
        titulo="Envío de documento",
        detalle=f"Documento para {empresa.razon_social}: {estado_texto}.",
    )
    auditoria.anotar(
        db,
        actor=actor,
        accion="enviar_documento",
        entidad="envio",
        entidad_id=envio.id,
        despues={"estado": envio.estado.value, "intentos": envio.intentos},
        evento_id=evento.id,
    )
    await db.commit()
    return envio


async def enviar_correo_manual(
    db: AsyncSession,
    *,
    empresa_id: uuid.UUID,
    plantilla_version_id: uuid.UUID,
    destinatario: str | None,
    actor: Usuario,
    evento: Evento,
) -> Envio:
    """Envío manual de un correo de texto plano desde plantilla publicada (invitación o
    nutrición). Todo sale del buzón de EMC; nunca del correo del ejecutivo (RF-57, RF-59)."""
    from app.modules.documents import service as documentos_service
    from app.modules.documents.schemas import PeticionGenerarDocumento
    from app.modules.templates import service as plantillas_service

    empresa = await db.get(Empresa, empresa_id)
    if empresa is None:
        raise error_no_encontrado("Empresa")
    if actor.rol != Rol.ADMIN and empresa.propietario_id != actor.id:
        from app.core.errors import error_prohibido

        raise error_prohibido("Esta empresa pertenece a otro ejecutivo.")
    version = await db.get(
        __import__("app.models.documentos", fromlist=["PlantillaVersion"]).PlantillaVersion,
        plantilla_version_id,
    )
    if version is None:
        raise error_no_encontrado("Versión de plantilla")
    from app.models.enums import EstadoPlantilla

    if version.estado != EstadoPlantilla.PUBLICADA:
        raise APIError(
            "plantilla_no_publicada",
            "Solo se envían correos desde plantillas publicadas.",
            409,
        )
    plantilla = await plantillas_service.repository.buscar(db, version.plantilla_id)
    if plantilla is None:
        raise error_no_encontrado("Plantilla")

    para = (destinatario or empresa.correo or "").strip()
    if not para:
        raise APIError("sin_destinatario", "La empresa no tiene correo registrado.", 422)
    await _validar_envio(db, destinatario=para, empresa=empresa)

    # Cuerpo de texto plano renderizado con las variables permitidas (docs/09).
    import json as _json

    bloques = _json.loads(version.bloques) if version.bloques else []
    contexto = await documentos_service._construir_contexto(
        db,
        datos=PeticionGenerarDocumento(plantilla_version_id=version.id, empresa_id=empresa.id),
        plantilla_version=version,
        actor=actor,
        evento=evento,
    )
    parrafos = []
    from jinja2.sandbox import SandboxedEnvironment

    entorno = SandboxedEnvironment(autoescape=False)
    entorno.filters["capitalizar"] = lambda t: t[:1].upper() + t[1:] if t else t
    for bloque in bloques:
        parrafos.append(entorno.from_string(bloque["contenido"]).render(**contexto))
    cuerpo = "\n\n".join(parrafos)
    cuerpo += (
        "\n\n--\nEMC Producciones · "
        + REMITENTE_EMC
        + "\nSi no desea recibir más correos, responda a este mensaje con la palabra BAJA."
    )

    envio = Envio(
        evento_id=evento.id,
        empresa_id=empresa.id,
        tipo=plantilla.tipo if hasattr(plantilla.tipo, "value") else str(plantilla.tipo),
        destinatario=para,
        documento_id=None,
        estado=EstadoEnvio.EN_COLA,
        intentos=0,
    )
    db.add(envio)
    await db.flush()
    await _intentar_envio(
        db, envio=envio, destinatario=para, asunto=version.asunto or "EXPOINCO 2027", cuerpo=cuerpo
    )
    ejecutivo_id = empresa.propietario_id or (actor.id if actor.rol == Rol.EJECUTIVO else None)
    estado_texto = "enviado" if envio.estado == EstadoEnvio.ENVIADO else f"fallido ({envio.error})"
    await _avisar_ejecutivo(
        db,
        ejecutivo_id=ejecutivo_id,
        titulo="Envío de correo",
        detalle=f"Correo para {empresa.razon_social}: {estado_texto}.",
    )
    auditoria.anotar(
        db,
        actor=actor,
        accion="enviar_correo",
        entidad="envio",
        entidad_id=envio.id,
        despues={"estado": envio.estado.value, "intentos": envio.intentos},
        evento_id=evento.id,
    )
    await db.commit()
    return envio


async def enviar_prueba(db: AsyncSession, *, actor: Usuario, evento: Evento) -> Envio:
    """Correo de prueba de la cuenta de envío, al propio Admin (docs/03 «Cuenta de envío»)."""
    valores = await configuracion_correo(db)
    if not valores.get("password_buzon_cifrada"):
        raise APIError(
            "cuenta_sin_configurar",
            "Registre primero la contraseña del buzón en el panel.",
            409,
        )
    descifrar(valores["password_buzon_cifrada"])  # verifica que la clave maestra sigue válida
    envio = Envio(
        evento_id=evento.id,
        empresa_id=None,
        tipo="prueba",
        destinatario=actor.correo,
        estado=EstadoEnvio.EN_COLA,
        intentos=0,
    )
    db.add(envio)
    await db.flush()
    await _intentar_envio(
        db,
        envio=envio,
        destinatario=actor.correo,
        asunto="Correo de prueba · EXPOINCO",
        cuerpo="Este es un correo de prueba de la cuenta de envío de EXPOINCO 2027.",
    )
    await db.commit()
    return envio


async def listar_envios(
    db: AsyncSession, *, estado: str | None = None, limite: int = 100
) -> list[Envio]:
    consulta = select(Envio).order_by(Envio.creado_en.desc()).limit(min(limite, 500))
    if estado:
        consulta = consulta.where(Envio.estado == EstadoEnvio(estado))
    return list((await db.scalars(consulta)).all())


async def reintentar_envio(
    db: AsyncSession, *, envio_id: uuid.UUID, actor: Usuario, evento: Evento
) -> Envio:
    """Reintento manual de un envío fallido, con hasta 3 intentos nuevos (Admin)."""
    if actor.rol != Rol.ADMIN:
        from app.core.errors import error_prohibido

        raise error_prohibido("Solo el Admin reintenta envíos.")
    envio = await db.get(Envio, envio_id)
    if envio is None:
        raise error_no_encontrado("Envío")
    if envio.estado != EstadoEnvio.FALLIDO:
        raise APIError("no_fallido", "Solo se reintentan envíos fallidos.", 409)

    from app.models.documentos import Archivo, Documento

    adjunto = None
    asunto = "Documento EXPOINCO 2027"
    cuerpo = "Adjuntamos el documento solicitado de EXPOINCO 2027.\n\nEMC Producciones."
    if envio.documento_id:
        documento = await db.get(Documento, envio.documento_id)
        if documento and documento.archivo_id:
            archivo = await db.get(Archivo, documento.archivo_id)
            if archivo:
                from app.core.almacenamiento import leer_archivo

                adjunto = (archivo.nombre, "application/pdf", await leer_archivo(archivo))
    envio.estado = EstadoEnvio.EN_COLA
    envio.error = None
    envio.intentos = 0
    await _intentar_envio(
        db,
        envio=envio,
        destinatario=envio.destinatario,
        asunto=asunto,
        cuerpo=cuerpo,
        adjunto=adjunto,
    )
    auditoria.anotar(
        db,
        actor=actor,
        accion="reintentar_envio",
        entidad="envio",
        entidad_id=envio.id,
        despues={"estado": envio.estado.value, "intentos": envio.intentos},
        evento_id=evento.id,
    )
    await db.commit()
    return envio
