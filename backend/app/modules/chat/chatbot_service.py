"""Servicios del ChatBot de WhatsApp (docs/08 «Permisos», RF-52 a RF-55, docs/05 §1.9 y §4).

El ChatBot corre en el teléfono del ejecutivo; estos servicios son lo que la API le ofrece:

- `consulta`: lee o pide el código de constancia; no lee imágenes ni PDF (RF-54). Con código
  válido desde el número registrado responde con opciones; si el número no coincide, solo
  avisa al ejecutivo. Si llega una foto o archivo, avisa sin leerlo (RF-55).
- `elegir_pago`: pasa a En negociación congelando el precio y devuelve cuentas activas,
  enlace al QR y enlace al modelo de contrato (RF-52).
- `propuesta`: enlace de propuesta solo con plantilla oficial publicada y precios vigentes
  (RF-53).
- `empresa`: cliente que escribe directo (docs/05 §4): duplicados, empresa nueva con ese
  ejecutivo o invitación al plano web.
- `contexto`: reglas obligatorias y guiones de datos en vivo (orden de respuesta de docs/08).
- `derivar`: avisa al ejecutivo y devuelve la pausa configurable del chat.
"""

import re
import uuid
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import APIError, error_no_encontrado, error_prohibido
from app.core.telefonos import normalizar_whatsapp
from app.models.catalogo import Conocimiento, CuentaPago, Paquete, Stand
from app.models.documentos import PlantillaVersion
from app.models.empresas import Empresa
from app.models.enums import EstadoPlantilla, Rol
from app.models.evento import Configuracion, Evento
from app.models.operaciones import Operacion
from app.models.usuarios import Notificacion, Usuario
from app.modules.documents import service as documentos_service
from app.modules.reservations.service import aplicar_transicion

CODIGO_OPERACION = re.compile(r"\bOP-\d{4,}\b", re.IGNORECASE)

CLAVE_CONFIG_CHATBOT = "chatbot"
CONFIG_CHATBOT = {"pausa_derivacion_horas": 2}


async def configuracion_chatbot(db: AsyncSession) -> dict:
    registro = await db.scalar(
        select(Configuracion).where(Configuracion.clave == CLAVE_CONFIG_CHATBOT)
    )
    valores = dict(CONFIG_CHATBOT)
    if registro is not None and isinstance(registro.valor, dict):
        valores.update({k: v for k, v in registro.valor.items() if v})
    return valores


async def guardar_configuracion_chatbot(
    db: AsyncSession, *, datos, actor: Usuario, evento_id: uuid.UUID
) -> dict:
    """El Admin publica los parámetros del ChatBot; las apps los consumen (docs/08)."""
    if actor.rol != Rol.ADMIN:
        raise error_prohibido("Solo el Admin configura el ChatBot.")
    valores = await configuracion_chatbot(db)
    cambios = datos.model_dump(exclude_unset=True)
    valores.update({k: v for k, v in cambios.items() if v})
    registro = await db.scalar(
        select(Configuracion).where(Configuracion.clave == CLAVE_CONFIG_CHATBOT)
    )
    if registro is None:
        db.add(
            Configuracion(clave=CLAVE_CONFIG_CHATBOT, valor=valores, version=1, evento_id=evento_id)
        )
    else:
        registro.valor = valores
        registro.version += 1
    from app.modules.audit import service as auditoria

    auditoria.anotar(
        db,
        actor=actor,
        accion="configurar_chatbot",
        entidad="configuracion",
        despues=valores,
        evento_id=evento_id,
    )
    await db.commit()
    return valores


def _extraer_codigo(texto: str) -> str | None:
    coincidencia = CODIGO_OPERACION.search(texto or "")
    return coincidencia.group(0).upper() if coincidencia else None


async def _operacion_por_codigo(db: AsyncSession, codigo: str) -> Operacion | None:
    from sqlalchemy.orm import selectinload

    return await db.scalar(
        select(Operacion)
        .options(selectinload(Operacion.stands))
        .where(Operacion.codigo == codigo.upper())
    )


async def consulta(db: AsyncSession, *, datos, actor: Usuario, evento: Evento) -> dict:
    """Procesa un mensaje entrante del cliente (docs/05 §1.9, RF-54, RF-55).

    - tipo «archivo»: no se lee; se avisa al ejecutivo y se pide el código.
    - texto con código de constancia válido y número registrado: opciones de docs/05 §1.9.
    - código válido pero número distinto: solo se avisa al ejecutivo.
    - sin código: se pide el código y se ofrece el contexto oficial.
    """
    telefono_norm = normalizar_whatsapp(datos.telefono)

    if datos.tipo == "archivo":
        # RF-55: la app avisa al ejecutivo sin leer la imagen ni el PDF.
        await _avisar_al_ejecutivo_del_telefono(
            db,
            telefono_norm=telefono_norm,
            evento=evento,
            titulo="Llegó una foto o archivo",
            detalle=(
                f"El número {datos.telefono} envió un archivo. El ChatBot no lo lee: "
                "revíselo usted y responda."
            ),
        )
        await db.commit()
        return {
            "accion": "pedir_codigo",
            "respuesta": (
                "Recibí su archivo, pero no puedo revisarlo. ¿Me comparte el código de su "
                "constancia de reserva (por ejemplo OP-000123)?"
            ),
            "aviso_enviado": True,
        }

    codigo = _extraer_codigo(datos.texto or "")
    if not codigo:
        return {
            "accion": "pedir_codigo",
            "respuesta": (
                "Para atender su reserva necesito el código de su constancia "
                "(por ejemplo OP-000123). Lo encuentra en el mensaje de confirmación."
            ),
        }

    operacion = await _operacion_por_codigo(db, codigo)
    if operacion is None or operacion.evento_id != evento.id:
        return {
            "accion": "codigo_no_encontrado",
            "respuesta": (
                f"No encuentro ninguna reserva con el código {codigo}. Verifíquelo, por favor."
            ),
        }

    empresa = await db.get(Empresa, operacion.empresa_id)
    registrado = bool(
        empresa and empresa.whatsapp_normalizado and empresa.whatsapp_normalizado == telefono_norm
    )
    if not registrado:
        # docs/05 §1.9: si el número no coincide, solo avisa al ejecutivo.
        await _avisar_al_ejecutivo_del_telefono(
            db,
            telefono_norm=empresa.whatsapp_normalizado if empresa else telefono_norm,
            evento=evento,
            titulo="Código de reserva desde otro número",
            detalle=(
                f"El número {datos.telefono} escribió con el código {codigo}, que pertenece a "
                f"{empresa.razon_social if empresa else 'otra empresa'}. No se compartieron datos."
            ),
            ejecutivo_id=operacion.ejecutivo_id,
        )
        await db.commit()
        return {
            "accion": "avisar_ejecutivo",
            "respuesta": (
                "Por seguridad no puedo compartir datos de la reserva desde este número. "
                "Un ejecutivo le contactará."
            ),
            "aviso_enviado": True,
        }

    codigos_stand = []
    for linea in operacion.stands:
        stand = await db.get(Stand, linea.stand_id)
        if stand:
            codigos_stand.append(stand.codigo)
    return {
        "accion": "ofrecer_opciones",
        "codigo": operacion.codigo,
        "empresa": empresa.razon_social if empresa else "",
        "stands": codigos_stand,
        "estado": operacion.fase.value,
        "total": str(Decimal(operacion.total)),
        "opciones": [
            {"id": 1, "texto": "Realizar pago (contado o 2 cuotas): cuenta o enlace al QR"},
            {"id": 2, "texto": "Coordinar con el ejecutivo"},
            {"id": 3, "texto": "Enlace del modelo de contrato"},
            {"id": 4, "texto": "Solicitar un descuento (lo atiende el ejecutivo)"},
        ],
        "respuesta": (
            f"Encontré su reserva {operacion.codigo} de {empresa.razon_social if empresa else ''} "
            f"para {', '.join(codigos_stand)}. ¿Cómo desea continuar?"
        ),
    }


async def _avisar_al_ejecutivo_del_telefono(
    db: AsyncSession,
    *,
    telefono_norm: str | None,
    evento: Evento,
    titulo: str,
    detalle: str,
    ejecutivo_id: uuid.UUID | None = None,
) -> None:
    """Avisa al ejecutivo propietario de la empresa con ese WhatsApp, si existe."""
    destino = ejecutivo_id
    if destino is None and telefono_norm:
        empresa = await db.scalar(
            select(Empresa).where(
                Empresa.evento_id == evento.id, Empresa.whatsapp_normalizado == telefono_norm
            )
        )
        if empresa and empresa.propietario_id:
            destino = empresa.propietario_id
    if destino is None:
        return
    db.add(Notificacion(usuario_id=destino, tipo="chatbot", titulo=titulo, detalle=detalle[:500]))


async def elegir_pago(db: AsyncSession, *, datos, actor: Usuario, evento: Evento) -> dict:
    """El cliente elige pagar: En negociación con precio congelado + cuentas y enlaces (RF-52)."""
    codigo = _extraer_codigo(datos.codigo or "") or (datos.codigo or "").upper()
    operacion = await _operacion_por_codigo(db, codigo)
    if operacion is None or operacion.evento_id != evento.id:
        raise error_no_encontrado("Reserva con ese código")
    empresa = await db.get(Empresa, operacion.empresa_id)
    if (
        empresa is None
        or not empresa.whatsapp_normalizado
        or empresa.whatsapp_normalizado != normalizar_whatsapp(datos.telefono)
    ):
        raise APIError(
            "numero_no_registrado",
            "El número no coincide con el registrado en la reserva.",
            403,
        )

    # El ChatBot nunca registra pagos ni cambia precios: solo pasa a negociación (docs/08).
    from app.models.enums import FaseOperacion
    from app.modules.reservations.states import Disparador

    if operacion.fase == FaseOperacion.BLOQUEO:
        await aplicar_transicion(
            db,
            operacion_id=operacion.id,
            disparador=Disparador.ELEGIR_PAGO_CHATBOT,
            usuario=actor,
            motivo=f"El cliente eligió pago {datos.forma_pago} por ChatBot",
            confirmar=False,
        )
        operacion.forma_pago = datos.forma_pago

    cuentas = (
        await db.scalars(
            select(CuentaPago)
            .where(CuentaPago.evento_id == evento.id, CuentaPago.activa.is_(True))
            .order_by(CuentaPago.orden)
        )
    ).all()

    # Enlaces temporales: QR y modelo de contrato (RF-52, RF-56).
    from app.modules.documents import schemas as documentos_schemas

    enlace_qr = None
    if any(c.imagen_qr for c in cuentas):
        enlace = await documentos_service.crear_enlace_temporal(
            db,
            datos=documentos_schemas.PeticionCrearEnlace(
                tipo="qr", recurso=f"cuentas:{evento.id}", validez_horas=24
            ),
            actor=None,
            evento=evento,
        )
        enlace_qr = f"/v1/public/enlaces/{enlace.token}"

    enlace_contrato = None
    plantilla_contrato = await db.scalar(
        select(PlantillaVersion)
        .where(
            PlantillaVersion.estado == EstadoPlantilla.PUBLICADA,
            PlantillaVersion.plantilla_id.in_(
                select(
                    __import__("app.models.documentos", fromlist=["Plantilla"]).Plantilla.id
                ).where(
                    __import__("app.models.documentos", fromlist=["Plantilla"]).Plantilla.tipo
                    == "contrato"
                )
            ),
        )
        .limit(1)
    )
    if plantilla_contrato is not None:
        enlace = await documentos_service.crear_enlace_temporal(
            db,
            datos=documentos_schemas.PeticionCrearEnlace(
                tipo="contrato_modelo",
                recurso=f"plantilla:{plantilla_contrato.id}",
                validez_horas=72,
            ),
            actor=None,
            evento=evento,
        )
        enlace_contrato = f"/v1/public/enlaces/{enlace.token}"

    # «Para concretar la venta notifica al ejecutivo con el historial» (docs/05 §1.9).
    if operacion.ejecutivo_id:
        db.add(
            Notificacion(
                usuario_id=operacion.ejecutivo_id,
                tipo="chatbot",
                titulo="Cliente eligió pagar",
                detalle=(
                    f"{empresa.razon_social} eligió pago {datos.forma_pago} para la reserva "
                    f"{operacion.codigo}. Revise el chat y concrete la venta."
                ),
                recurso=f"operacion:{operacion.id}",
            )
        )
    await db.commit()

    return {
        "codigo": operacion.codigo,
        "estado": "en_negociacion",
        "forma_pago": datos.forma_pago,
        "total": str(Decimal(operacion.total)),
        "precio_congelado": True,
        "cuentas": [
            {
                "banco": c.banco,
                "titular": c.titular,
                "numero": c.numero,
                "tipo": c.tipo_cuenta,
                "moneda": c.moneda,
                "instrucciones": c.instrucciones,
            }
            for c in cuentas
        ],
        "enlace_qr": enlace_qr,
        "enlace_modelo_contrato": enlace_contrato,
        "nota": (
            "El ChatBot no valida comprobantes ni registra pagos: el ejecutivo registrará su pago."
        ),
    }


async def propuesta(db: AsyncSession, *, datos, actor: Usuario, evento: Evento) -> dict:
    """Enlace de propuesta SOLO con plantilla oficial publicada y precios vigentes (RF-53)."""
    from app.models.documentos import Plantilla

    plantilla = await db.scalar(
        select(Plantilla)
        .where(
            Plantilla.evento_id == evento.id,
            Plantilla.tipo == "propuesta",
            Plantilla.versiones.any(PlantillaVersion.estado == EstadoPlantilla.PUBLICADA),
        )
        .limit(1)
    )
    if plantilla is None:
        raise APIError(
            "sin_plantilla_propuesta",
            "No hay una plantilla oficial de propuesta publicada: el ChatBot no puede enviar "
            "el enlace (RF-53). El ejecutivo puede compartirla manualmente.",
            409,
        )
    version = next(v for v in plantilla.versiones if v.estado == EstadoPlantilla.PUBLICADA)

    from sqlalchemy.orm import selectinload

    paquetes = (
        await db.scalars(
            select(Paquete)
            .options(selectinload(Paquete.beneficios))
            .where(Paquete.evento_id == evento.id, Paquete.activo.is_(True))
            .order_by(Paquete.orden)
        )
    ).all()
    from app.modules.documents import schemas as documentos_schemas

    enlace = await documentos_service.crear_enlace_temporal(
        db,
        datos=documentos_schemas.PeticionCrearEnlace(
            tipo="propuesta", recurso=f"plantilla:{version.id}", validez_horas=72
        ),
        actor=None,
        evento=evento,
    )
    await db.commit()
    return {
        "enlace_propuesta": f"/v1/public/enlaces/{enlace.token}",
        "vence_en": enlace.vence_en,
        "plantilla": plantilla.nombre,
        "precios_vigentes": [
            {"paquete": p.nombre, "precio": str(Decimal(p.precio))} for p in paquetes
        ],
    }


async def empresa_directa(db: AsyncSession, *, datos, actor: Usuario, evento: Evento) -> dict:
    """Cliente que escribe directo al WhatsApp del ejecutivo (docs/05 §4).

    La app consulta duplicados: empresa nueva queda con ese ejecutivo (origen `whatsapp`);
    de otro ejecutivo, se la invita a ver el plano en la web con el enlace.
    """
    from app.modules.companies import schemas as empresas_schemas
    from app.modules.companies import service as empresas_service
    from app.modules.duplicates import service as duplicados

    existentes = await duplicados.buscar_duplicado(
        db, evento_id=evento.id, correo=datos.correo, whatsapp=datos.whatsapp
    )
    if existentes:
        empresa = existentes[0].empresa
        if empresa.propietario_id == actor.id:
            return {
                "accion": "continuar",
                "empresa_id": str(empresa.id),
                "mensaje": "La empresa ya es de su cartera: continúe la atención.",
            }
        from app.core.config import get_settings

        web = (
            get_settings().cors_origenes.split(",")[0].strip()
            or "https://www.expoinmobiliariayconstruccion.com"
        )
        return {
            "accion": "invitar_plano_web",
            "mensaje": (
                "Esa empresa ya la atiende otro ejecutivo: invítela a ver el plano en la web "
                "con el enlace (docs/05 §4). No se comparten datos de la cartera ajena."
            ),
            "url_plano": f"{web}/#plano",
        }

    creada = await empresas_service.crear_empresa(
        db,
        datos=empresas_schemas.PeticionCrearEmpresa(
            razon_social=datos.razon_social,
            correo=datos.correo,
            whatsapp=datos.whatsapp,
            pais=datos.pais,
            contacto_nombre=datos.contacto_nombre,
            origen=datos.origen,
        ),
        evento=evento,
        actor=actor,
    )
    return {
        "accion": "empresa_nueva",
        "empresa_id": str(creada.id),
        "propietario_id": str(actor.id),
        "mensaje": "Empresa nueva registrada en su cartera.",
    }


async def contexto(db: AsyncSession, *, evento: Evento) -> dict:
    """Reglas obligatorias, conocimiento oficial y guiones con datos en vivo (docs/08)."""
    conocimientos = (
        await db.scalars(
            select(Conocimiento)
            .where(Conocimiento.evento_id == evento.id, Conocimiento.activo.is_(True))
            .order_by(Conocimiento.obligatorio.desc(), Conocimiento.titulo)
        )
    ).all()
    stands = (
        await db.scalars(
            select(Stand)
            .where(Stand.evento_id == evento.id, Stand.habilitado.is_(True))
            .order_by(Stand.numero)
        )
    ).all()
    from sqlalchemy.orm import selectinload

    paquetes = (
        await db.scalars(
            select(Paquete)
            .options(selectinload(Paquete.beneficios))
            .where(Paquete.evento_id == evento.id, Paquete.activo.is_(True))
            .order_by(Paquete.orden)
        )
    ).all()
    from app.modules.pricing import service as precios_service

    promociones = await precios_service.listar_promociones(
        db, evento_id=evento.id, solo_vigentes=True
    )
    return {
        "reglas_obligatorias": [
            {"titulo": c.titulo, "texto": c.texto} for c in conocimientos if c.obligatorio
        ],
        "conocimiento_oficial": [
            {"titulo": c.titulo, "texto": c.texto} for c in conocimientos if not c.obligatorio
        ],
        "guiones": {
            "evento": {
                "nombre": evento.nombre,
                "fecha_inicio": evento.fecha_inicio.isoformat(),
                "fecha_fin": evento.fecha_fin.isoformat(),
                "lugar": evento.lugar,
            },
            "stands": [
                {"codigo": s.codigo, "sector": s.sector, "area_m2": str(s.area)} for s in stands
            ],
            "paquetes": [
                {
                    "nombre": p.nombre,
                    "precio": str(Decimal(p.precio)),
                    "stands_incluidos": p.stands_incluidos,
                    "beneficios": [b.texto for b in p.beneficios],
                }
                for p in paquetes
            ],
            "promociones": [
                {"nombre": p.nombre, "tipo": p.tipo, "valor": str(Decimal(p.valor))}
                for p in promociones
            ],
        },
    }


async def derivar(db: AsyncSession, *, datos, actor: Usuario, evento: Evento) -> dict:
    """Derivación: avisa al ejecutivo y devuelve la pausa configurable (docs/08 «Derivación»)."""
    from app.core.security import ahora

    ajuste = await configuracion_chatbot(db)
    ejecutivo_id = datos.ejecutivo_id or (actor.id if actor.rol == Rol.EJECUTIVO else None)
    if ejecutivo_id is None and datos.empresa_id:
        empresa = await db.get(Empresa, datos.empresa_id)
        ejecutivo_id = empresa.propietario_id if empresa else None
    if ejecutivo_id is None:
        raise APIError("sin_ejecutivo", "No hay ejecutivo a quien derivar.", 422)
    db.add(
        Notificacion(
            usuario_id=ejecutivo_id,
            tipo="derivacion",
            titulo="Chat derivado: el cliente pide atención",
            detalle=f"Motivo: {datos.motivo or 'solicitud del cliente'}. Chat en pausa.",
            recurso=f"empresa:{datos.empresa_id}" if datos.empresa_id else None,
        )
    )
    await db.commit()
    horas = int(ajuste.get("pausa_derivacion_horas", 2))
    from datetime import timedelta

    return {
        "derivado": True,
        "pausa_horas": horas,
        "pausa_hasta": (ahora() + timedelta(hours=horas)).isoformat(),
        "aviso": "Se avisó al ejecutivo y el chat queda en pausa (docs/08).",
    }
