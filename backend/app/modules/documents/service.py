"""Generación de documentos de una hoja desde plantillas publicadas (docs/09, RF-21).

- El contexto se construye SIEMPRE desde la base de datos: empresa, contacto, stands,
  paquete, totales, ejecutivo, evento, remitente, marca, sitio, condiciones y QR.
- Los bloques se renderizan en sandbox con las variables permitidas; después se insertan
  en el layout (membrete o invitación) y se genera el PDF de UNA hoja; si no cabe, se
  rechaza con `document_overflow`.
- El archivo emitido es inmutable aunque cambie la plantilla: los datos se copian al
  documento (docs/04, docs/09).
- En los contratos, la API añade el bloque no editable «Datos de pago» con las cuentas
  activas (RF-35, docs/09 «Pago para cerrar la venta»).
"""

import json
import secrets
import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.almacenamiento import guardar_archivo, leer_archivo
from app.core.errors import APIError, error_no_encontrado, error_prohibido
from app.core.pdf import html_a_pdf_una_hoja, renderizar_html
from app.models.catalogo import CuentaPago, Paquete, Stand
from app.models.documentos import Documento, PlantillaVersion
from app.models.empresas import Empresa
from app.models.enums import EstadoPlantilla, Rol, TipoPlantilla
from app.models.evento import Configuracion, Evento, Rubro
from app.models.operaciones import Operacion
from app.models.usuarios import Usuario
from app.modules.audit import service as auditoria
from app.modules.documents import repository
from app.modules.documents.schemas import PeticionGenerarDocumento
from app.modules.templates import service as plantillas_service

MESES = [
    "enero",
    "febrero",
    "marzo",
    "abril",
    "mayo",
    "junio",
    "julio",
    "agosto",
    "septiembre",
    "octubre",
    "noviembre",
    "diciembre",
]

SITIO_POR_DEFECTO = "https://www.expoinmobiliariayconstruccion.com"


def _fecha_larga(a, b=None) -> str:
    if b is None or a == b:
        return f"el {a.day} de {MESES[a.month - 1]} de {a.year}"
    if (a.year, a.month) == (b.year, b.month):
        return f"del {a.day} al {b.day} de {MESES[a.month - 1]} de {a.year}"
    if a.year == b.year:
        return f"del {a.day} de {MESES[a.month - 1]} al {b.day} de {MESES[b.month - 1]} de {a.year}"
    return (
        f"del {a.day} de {MESES[a.month - 1]} de {a.year} "
        f"al {b.day} de {MESES[b.month - 1]} de {b.year}"
    )


def _fmt_dinero(valor: Decimal | None) -> str:
    if valor is None:
        return ""
    entero = f"{Decimal(valor):,.2f}"
    return entero.replace(",", "_").replace(".", ",").replace("_", ".")


async def _paquete_con_beneficios(db: AsyncSession, paquete_id: uuid.UUID | None) -> Paquete | None:
    """Carga explícita de los beneficios: en asíncrono no hay carga perezosa."""
    if paquete_id is None:
        return None

    return await db.scalar(
        select(Paquete).options(selectinload(Paquete.beneficios)).where(Paquete.id == paquete_id)
    )


async def _config(db: AsyncSession, clave: str) -> dict:
    registro = await db.scalar(select(Configuracion).where(Configuracion.clave == clave))
    return registro.valor if registro and isinstance(registro.valor, dict) else {}


async def _stands_del_documento(db, datos, operacion: Operacion | None) -> list[dict]:
    """Lista `stands[]` de docs/09: código, sector, área, paquete y precio."""
    lineas: list[dict] = []
    if operacion is not None:
        activas = (linea for linea in operacion.stands if linea.activo)
        for linea in sorted(activas, key=lambda linea: linea.creado_en):
            stand = await db.get(Stand, linea.stand_id)
            if stand is None:
                continue
            paquete = await _paquete_con_beneficios(db, linea.paquete_id)
            lineas.append(
                {
                    "stand_id": stand.id,
                    "codigo": stand.codigo,
                    "sector": stand.sector,
                    "area_m2": str(stand.area),
                    "paquete": paquete.nombre if paquete else "",
                    "precio": str(linea.precio_aplicado),
                }
            )
        return lineas
    for item in datos.stands:
        stand = await db.get(Stand, item.stand_id)
        if stand is None:
            raise error_no_encontrado("Stand")
        paquete = await _paquete_con_beneficios(db, item.paquete_id)
        precio = (
            Decimal(paquete.precio)
            if paquete
            else (
                Decimal(stand.precio_fijo)
                if stand.precio_fijo is not None
                else (Decimal(stand.area) * Decimal(stand.precio_m2)).quantize(Decimal("0.01"))
            )
        )
        lineas.append(
            {
                "stand_id": stand.id,
                "codigo": stand.codigo,
                "sector": stand.sector,
                "area_m2": str(stand.area),
                "paquete": paquete.nombre if paquete else "",
                "precio": str(precio),
            }
        )
    return lineas


async def _construir_contexto(
    db: AsyncSession,
    *,
    datos: PeticionGenerarDocumento,
    plantilla_version: PlantillaVersion,
    actor: Usuario | None,
    evento: Evento,
) -> dict:
    # Contactos con carga explícita: en asíncrono no hay carga perezosa.

    empresa = await db.scalar(
        select(Empresa)
        .options(selectinload(Empresa.contactos))
        .where(Empresa.id == datos.empresa_id)
    )
    if empresa is None:
        raise error_no_encontrado("Empresa")
    # La operación se carga con sus líneas: en asíncrono no hay carga perezosa y el
    # documento lista los stands de la operación (detectado por el humo de W2).
    operacion = (
        await db.scalar(
            select(Operacion)
            .options(selectinload(Operacion.stands))
            .where(Operacion.id == datos.operacion_id)
        )
        if datos.operacion_id
        else None
    )
    if datos.operacion_id and operacion is None:
        raise error_no_encontrado("Operación")

    contacto_nombre = datos.contacto_nombre
    contacto_cargo = None
    if not contacto_nombre and empresa.contactos:
        principal = next((c for c in empresa.contactos if c.principal), empresa.contactos[0])
        contacto_nombre = principal.nombre
        contacto_cargo = principal.cargo

    rubro_nombre = ""
    if empresa.rubro_id:
        rubro = await db.get(Rubro, empresa.rubro_id)
        rubro_nombre = rubro.nombre if rubro else ""

    stands = await _stands_del_documento(db, datos, operacion)
    primero = stands[0] if stands else None
    stand_row = await db.get(Stand, primero["stand_id"]) if primero else None
    paquete_nombre = primero["paquete"] if primero else ""
    paquete_precio = Decimal(primero["precio"]) if primero else None
    paquete_row = None
    if primero and operacion is None and datos.stands and datos.stands[0].paquete_id:
        paquete_row = await _paquete_con_beneficios(db, datos.stands[0].paquete_id)
    elif operacion is not None and operacion.stands:
        activa = next((linea for linea in operacion.stands if linea.activo), None)
        if activa and activa.paquete_id:
            paquete_row = await _paquete_con_beneficios(db, activa.paquete_id)
    elif paquete_nombre:
        paquete_row = await db.scalar(
            select(Paquete)
            .options(selectinload(Paquete.beneficios))
            .where(Paquete.evento_id == evento.id, Paquete.nombre == paquete_nombre)
        )
    if paquete_row is not None:
        paquete_nombre = paquete_row.nombre
        paquete_precio = Decimal(paquete_row.precio)

    from sqlalchemy.orm import selectinload as _selectinload

    paquetes_activos = (
        await db.scalars(
            select(Paquete)
            .options(_selectinload(Paquete.beneficios))
            .where(Paquete.evento_id == evento.id, Paquete.activo.is_(True))
            .order_by(Paquete.orden)
        )
    ).all()

    # Ejecutivo: el de la operación, el propietario de la empresa o el actor si lo es.
    ejecutivo: Usuario | None = None
    if operacion is not None and operacion.ejecutivo_id:
        ejecutivo = await db.get(Usuario, operacion.ejecutivo_id)
    elif empresa.propietario_id:
        ejecutivo = await db.get(Usuario, empresa.propietario_id)
    if ejecutivo is None and actor is not None and actor.rol == Rol.EJECUTIVO:
        ejecutivo = actor

    empresa_cfg = await _config(db, "empresa")
    web_cfg = await _config(db, "web")
    legales_cfg = await _config(db, "textos_legales")
    marca = await plantillas_service.marca_vigente(db)
    sitio_url = web_cfg.get("url") or SITIO_POR_DEFECTO

    ahora = datetime.now(UTC)
    from zoneinfo import ZoneInfo

    from app.core.config import get_settings

    local = ahora.astimezone(ZoneInfo(get_settings().zona_horaria))
    validez_horas = datos.validez_horas
    validez_hasta = (
        (local + timedelta(hours=validez_horas)).strftime("%d/%m/%Y %H:%M") if validez_horas else ""
    )
    codigo = datos.codigo_documento
    if not codigo:
        cuantos = await db.scalar(select(func.count()).select_from(Documento)) or 0
        codigo = f"C-{cuantos + 1:06d}"

    from app.core.correo import REMITENTE_EMC

    remitente_whatsapp = (
        (ejecutivo.whatsapp if ejecutivo else None) or empresa_cfg.get("telefono") or ""
    )
    digitos = "".join(c for c in str(remitente_whatsapp) if c.isdigit())

    area_m2 = str(stand_row.area) if stand_row else "9.00"
    precio_m2 = Decimal(stand_row.precio_m2) if stand_row else Decimal("98.00")
    precio_base = (
        Decimal(stand_row.precio_fijo)
        if stand_row and stand_row.precio_fijo is not None
        else (Decimal(area_m2) * precio_m2).quantize(Decimal("0.01"))
    )

    total_final = (
        Decimal(operacion.total)
        if operacion
        else (Decimal(primero["precio"]) if primero else Decimal("0.00"))
    )
    descuento_pct = Decimal(operacion.descuento_pct) if operacion else Decimal("0.00")

    contexto = {
        "pagina": datos.pagina,
        "titulo": "EXPOINCO - Documento comercial",
        "asunto": plantilla_version.asunto or "Documento EXPOINCO",
        "empresa": {
            "razon_social": empresa.razon_social,
            "nit": empresa.nit or "",
            "rubro": rubro_nombre,
            "ciudad": empresa.ciudad or "",
            "pais": empresa.pais,
        },
        "contacto": {
            "nombre": contacto_nombre or "",
            "cargo": contacto_cargo or "",
            "saludo": "Estimados" if not contacto_nombre else f"Estimado(a) {contacto_nombre}",
            "correo": empresa.correo or "",
            "whatsapp": empresa.whatsapp or "",
        },
        "stand": {
            "codigo": primero["codigo"] if primero else "",
            "zona": primero["sector"] if primero else "",
            "tipo": "",
            "area_m2": area_m2,
            "precio_base": _fmt_dinero(precio_base),
            "precio_m2": str(precio_m2),
            "precio_m2_fmt": f"$ {_fmt_dinero(precio_m2)}",
            "beneficios_estandar": "Panelería, energía eléctrica, limpieza, seguridad y cenefa",
        },
        "stands": stands,
        "paquete": {
            "nombre": paquete_nombre,
            "precio": _fmt_dinero(paquete_precio) if paquete_precio is not None else "",
            "beneficios": "; ".join(b.texto for b in paquete_row.beneficios) if paquete_row else "",
        },
        "paquetes": [
            {
                "clave": p.nombre.lower(),
                "nombre": p.nombre,
                "precio_fmt": f"$ {_fmt_dinero(p.precio)} USD",
                "beneficios": [b.texto for b in p.beneficios],
            }
            for p in paquetes_activos
        ],
        "total": {
            "precio_stand": _fmt_dinero(precio_base),
            "precio_paquete": _fmt_dinero(paquete_precio) if paquete_precio is not None else "",
            "precio_aplicado": _fmt_dinero(total_final),
            "descuento": str(descuento_pct),
            "final": _fmt_dinero(total_final),
        },
        "moneda": "USD",
        "ejecutivo": {
            "nombre": ejecutivo.nombre if ejecutivo and ejecutivo.nombre else "",
            "cargo": "Ejecutivo comercial" if ejecutivo else "",
            "whatsapp": ejecutivo.whatsapp if ejecutivo else "",
            "correo": ejecutivo.correo if ejecutivo else "",
        },
        "evento": {
            "nombre": evento.nombre,
            "fecha": f"{evento.fecha_inicio.isoformat()} / {evento.fecha_fin.isoformat()}",
            "fecha_larga": _fecha_larga(evento.fecha_inicio, evento.fecha_fin),
            "anio": str(evento.fecha_inicio.year),
            "lugar": evento.lugar,
        },
        "documento": {
            "codigo": codigo,
            "fecha_emision": local.strftime("%Y-%m-%d"),
            "fecha_emision_larga": f"{local.day} de {MESES[local.month - 1]} de {local.year}",
            "validez_hasta": validez_hasta,
        },
        "remitente": {
            "razon_social": empresa_cfg.get("razon_social") or "EMC Producciones",
            "nit": empresa_cfg.get("nit") or "",
            "datos_legales": empresa_cfg.get("datos_legales") or "",
            "correo": empresa_cfg.get("correo_envio") or REMITENTE_EMC,
            "direccion": empresa_cfg.get("direccion") or "",
            "contacto": empresa_cfg.get("contacto") or "",
            "area": empresa_cfg.get("area") or "Dirección Comercial",
            "ciudad": empresa_cfg.get("ciudad") or "El Alto",
            "whatsapp": str(remitente_whatsapp),
            "whatsapp_url": f"https://wa.me/{digitos}" if digitos else sitio_url,
            "telefono_fijo": empresa_cfg.get("telefono") or "",
            "telefono_fijo_tel": "".join(
                c for c in str(empresa_cfg.get("telefono") or "") if c.isdigit() or c == "+"
            ),
            "mapa_url": empresa_cfg.get("mapa_url")
            or (
                "https://www.google.com/maps/search/?api=1&query="
                + (empresa_cfg.get("direccion") or "El Alto")
            ),
        },
        "marca": marca,
        "sitio": {"url": sitio_url},
        "condiciones": {
            "vigencia": legales_cfg.get("vigencia") or "",
            "pago": legales_cfg.get("pago") or "",
        },
        "qr_svg": "",
    }
    return contexto


def _qr_svg(url: str) -> str:
    import io

    import segno

    buffer = io.BytesIO()
    segno.make(url, error="m").save(
        buffer,
        kind="svg",
        xmldecl=False,
        nl=False,
        scale=1,
        border=1,
        dark="#0D0D0D",
        omitsize=True,
    )
    return buffer.getvalue().decode()


def _renderizar_cuerpo(bloques: list[dict], contexto: dict) -> str:
    """Renderiza los bloques permitidos a HTML saneado (autoescape del sandbox)."""
    from jinja2 import DictLoader  # noqa: F401
    from jinja2.sandbox import SandboxedEnvironment

    entorno = SandboxedEnvironment(autoescape=True)
    entorno.filters["capitalizar"] = lambda t: t[:1].upper() + t[1:] if t else t
    partes: list[str] = []
    for bloque in bloques:
        try:
            renderizado = entorno.from_string(bloque["contenido"]).render(**contexto)
        except Exception as error:
            raise APIError(
                "sintaxis_plantilla_invalida",
                f"No se pudo renderizar un bloque: {error}",
                422,
            ) from error
        parrafos = [
            f"<p>{p.strip().replace(chr(10), '<br>')}</p>"
            for p in renderizado.split("\n\n")
            if p.strip()
        ]
        partes.append("\n".join(parrafos))
    return "\n".join(partes)


async def _datos_de_pago(db: AsyncSession, *, evento_id: uuid.UUID) -> str:
    """Bloque no editable «Datos de pago» con las cuentas activas (RF-35, docs/09)."""
    cuentas = (
        await db.scalars(
            select(CuentaPago)
            .where(CuentaPago.evento_id == evento_id, CuentaPago.activa.is_(True))
            .order_by(CuentaPago.orden, CuentaPago.banco)
        )
    ).all()
    if not cuentas:
        return ""
    partes = ["<p><strong>Datos de pago</strong></p>"]
    for cuenta in cuentas:
        partes.append(
            f"<p>{cuenta.banco} · {cuenta.tipo_cuenta} N.º {cuenta.numero} · "
            f"{cuenta.titular} ({cuenta.moneda})"
            + (f" · {cuenta.instrucciones}" if cuenta.instrucciones else "")
            + (" · QR disponible por solicitud" if cuenta.imagen_qr else "")
            + "</p>"
        )
    return "\n".join(partes)


async def _generar_pdf(
    db: AsyncSession,
    *,
    datos: PeticionGenerarDocumento,
    plantilla_version: PlantillaVersion,
    plantilla,
    actor: Usuario | None,
    evento: Evento,
) -> tuple[bytes, dict]:
    contexto = await _construir_contexto(
        db, datos=datos, plantilla_version=plantilla_version, actor=actor, evento=evento
    )
    if plantilla.layout == "invitacion":
        contexto["qr_svg"] = _qr_svg(f"{contexto['sitio']['url']}/#plano")

    bloques = plantillas_service.bloques_de_json(plantilla_version.bloques)
    cuerpo = _renderizar_cuerpo(bloques, contexto)
    if plantilla.tipo == TipoPlantilla.CONTRATO.value:
        cuerpo += await _datos_de_pago(db, evento_id=evento.id)
    contexto["cuerpo_html"] = cuerpo

    plantilla_html = (
        "invitacion.html.j2" if plantilla.layout == "invitacion" else "membrete.html.j2"
    )
    html = renderizar_html(plantilla_html, contexto)
    return html_a_pdf_una_hoja(html), contexto


def _contexto_serializable(contexto: dict) -> str:
    return json.dumps(contexto, ensure_ascii=False, default=str)


async def generar_documento(
    db: AsyncSession, *, datos: PeticionGenerarDocumento, actor: Usuario | None, evento: Evento
) -> tuple[Documento, bytes]:
    """Emite el documento: PDF de una hoja, archivo privado y registro inmutable (RF-21).

    actor=None cuando lo genera el sistema, por ejemplo la constancia de una reserva web
    (docs/05 §1.6)."""
    version = await db.get(PlantillaVersion, datos.plantilla_version_id)
    if version is None:
        raise error_no_encontrado("Versión de plantilla")
    plantilla = await plantillas_service.repository.buscar(db, version.plantilla_id)
    if plantilla is None:
        raise error_no_encontrado("Plantilla")
    if version.estado != EstadoPlantilla.PUBLICADA:
        raise APIError(
            "plantilla_no_publicada",
            "Solo se generan documentos desde plantillas publicadas (docs/09).",
            409,
        )
    # Contactos con carga explícita: en asíncrono no hay carga perezosa.
    empresa = await db.scalar(
        select(Empresa)
        .options(selectinload(Empresa.contactos))
        .where(Empresa.id == datos.empresa_id)
    )
    if empresa is None:
        raise error_no_encontrado("Empresa")
    if actor is not None and actor.rol != Rol.ADMIN and empresa.propietario_id != actor.id:
        raise error_prohibido("Esta empresa pertenece a otro ejecutivo.")

    pdf, contexto = await _generar_pdf(
        db, datos=datos, plantilla_version=version, plantilla=plantilla, actor=actor, evento=evento
    )
    nombre = f"{contexto['documento']['codigo']}.pdf"
    archivo = await guardar_archivo(db, nombre=nombre, mime="application/pdf", contenido=pdf)

    documento = Documento(
        evento_id=evento.id,
        empresa_id=empresa.id,
        operacion_id=datos.operacion_id,
        plantilla_version_id=version.id,
        archivo_id=archivo.id,
        datos=_contexto_serializable(contexto),
        generado_por=actor.id if actor is not None else None,
    )
    await repository.crear_documento(db, documento)
    await db.flush()
    auditoria.anotar(
        db,
        actor=actor,
        accion="generar_documento",
        entidad="documento",
        entidad_id=documento.id,
        despues={"archivo": nombre, "plantilla": plantilla.nombre},
        evento_id=evento.id,
    )
    await db.commit()
    return documento, pdf


async def previsualizar_documento(
    db: AsyncSession, *, datos: PeticionGenerarDocumento, actor: Usuario, evento: Evento
) -> bytes:
    """Vista previa en PDF sin registrar nada. El Admin puede previsualizar borradores."""
    version = await db.get(PlantillaVersion, datos.plantilla_version_id)
    if version is None:
        raise error_no_encontrado("Versión de plantilla")
    plantilla = await plantillas_service.repository.buscar(db, version.plantilla_id)
    if plantilla is None:
        raise error_no_encontrado("Plantilla")
    if version.estado != EstadoPlantilla.PUBLICADA and actor.rol != Rol.ADMIN:
        raise APIError(
            "plantilla_no_publicada",
            "Solo se previsualizan versiones publicadas.",
            409,
        )
    pdf, _ = await _generar_pdf(
        db, datos=datos, plantilla_version=version, plantilla=plantilla, actor=actor, evento=evento
    )
    return pdf


async def descargar_documento(
    db: AsyncSession, *, documento_id: uuid.UUID, actor: Usuario
) -> tuple[str, bytes]:
    documento = await repository.buscar_documento(db, documento_id)
    if documento is None or documento.archivo_id is None:
        raise error_no_encontrado("Documento")
    empresa = await db.get(Empresa, documento.empresa_id)
    if actor.rol != Rol.ADMIN and (empresa is None or empresa.propietario_id != actor.id):
        raise error_prohibido("Este documento pertenece a otro ejecutivo.")
    from app.models.documentos import Archivo

    archivo = await db.get(Archivo, documento.archivo_id)
    if archivo is None:
        raise error_no_encontrado("Archivo")
    return archivo.nombre, await leer_archivo(archivo)


# ------------------------------------------------------------------ enlaces temporales


async def crear_enlace_temporal(db: AsyncSession, *, datos, actor: Usuario | None, evento: Evento):
    """Enlace temporal con token único para QR, contrato, propuesta o constancia (RF-56)."""
    from app.models.documentos import EnlacePublico

    vence = datetime.now(UTC) + timedelta(hours=datos.validez_horas)
    enlace = EnlacePublico(
        evento_id=evento.id,
        token=secrets.token_urlsafe(32),
        tipo=datos.tipo,
        recurso=datos.recurso.strip(),
        vence_en=vence,
    )
    await repository.crear_enlace(db, enlace)
    auditoria.anotar(
        db,
        actor=actor,
        accion="crear_enlace_temporal",
        entidad="enlace_publico",
        entidad_id=None,
        despues={"tipo": datos.tipo, "vence_en": vence.isoformat()},
        evento_id=evento.id,
    )
    await db.commit()
    return enlace


async def resolver_enlace(db: AsyncSession, *, token: str):
    """Ruta pública: devuelve el recurso o informa que venció / no existe (docs/06)."""
    enlace = await repository.buscar_enlace(db, token)
    if enlace is None:
        raise error_no_encontrado("Enlace")
    vence = enlace.vence_en
    if vence.tzinfo is None:
        vence = vence.replace(tzinfo=UTC)
    if vence <= datetime.now(UTC):
        raise APIError("enlace_vencido", "El enlace temporal ya venció.", 410)
    return enlace
