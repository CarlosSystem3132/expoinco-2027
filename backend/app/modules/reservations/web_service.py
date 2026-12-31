"""Reserva desde el plano web, flujo completo de docs/05 §1 (RF-14, RF-15, RF-51).

Retención → formulario → duplicados y vinculación → Bloqueado en una transacción →
constancia → aviso al ejecutivo y confirmación por correo → respuesta con código, stands,
ejecutivo, enlace de constancia y `wa.me` del ejecutivo asignado.
"""

import uuid
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.correo import REMITENTE_EMC
from app.core.errors import APIError, error_no_encontrado
from app.models.catalogo import Paquete, Stand
from app.models.empresas import Seguimiento
from app.models.enums import EstadoUsuario, Origen, TipoSeguimiento
from app.models.evento import Evento
from app.models.usuarios import Notificacion, Usuario
from app.modules.companies import service as empresas_service
from app.modules.documents import service as documentos_service
from app.modules.outbound import service as outbound_service
from app.modules.reservations import schemas, service
from app.modules.reservations.states import Actor
from app.modules.templates import repository as plantillas_repo


def enlace_whatsapp(whatsapp: str, texto: str) -> str:
    digitos = "".join(c for c in whatsapp if c.isdigit())
    from urllib.parse import quote

    return f"https://wa.me/{digitos}?text={quote(texto)}"


async def _validar_paquetes(db: AsyncSession, evento: Evento, lineas) -> None:
    """Por paquete, la cantidad de stands es exacta (docs/07 «Stands y paquetes»)."""
    por_paquete: dict[uuid.UUID, int] = {}
    for linea in lineas:
        if linea.paquete_id:
            por_paquete[linea.paquete_id] = por_paquete.get(linea.paquete_id, 0) + 1
    for paquete_id, cuantos in por_paquete.items():
        paquete = await db.get(Paquete, paquete_id)
        if paquete is None or paquete.evento_id != evento.id or not paquete.activo:
            raise error_no_encontrado("Paquete")
        if paquete.stands_incluidos != cuantos:
            raise APIError(
                "cantidad_de_stands_invalida",
                f"El paquete {paquete.nombre} incluye exactamente "
                f"{paquete.stands_incluidos} stand(s); eligió {cuantos}.",
                422,
                {"paquete": paquete.nombre, "esperados": paquete.stands_incluidos},
            )


async def confirmar_reserva_web(
    db: AsyncSession, *, datos, evento: Evento, ip: str | None = None
) -> dict:
    """docs/05 §1.5 a §1.8: bloquea, genera constancia, avisa y devuelve el enlace correcto."""
    # 1. Duplicados y vinculación (docs/07 «Empresas y cartera»). El formulario web usa
    #    el mismo detector de duplicados que el alta manual.
    from app.modules.companies import schemas as empresas_schemas

    rubro_id = await empresas_service.resolver_rubro_id(db, rubro=datos.rubro)
    datos_empresa = empresas_schemas.PeticionCrearEmpresa(
        razon_social=datos.empresa,
        rubro_id=rubro_id,
        correo=datos.correo,
        whatsapp=datos.whatsapp,
        telefono=datos.telefono,
        pais=datos.pais,
        contacto_nombre=datos.contacto_nombre,
        contacto_cargo=datos.contacto_cargo,
        origen=Origen.WEB,
    )
    empresa, creada = await empresas_service.vincular_o_crear_para_reserva(
        db, evento=evento, datos=datos_empresa, origen=Origen.WEB
    )
    if not empresa.propietario_id:
        raise APIError(
            "sin_ejecutivo_disponible",
            "No hay ejecutivos disponibles para atender la reserva. "
            "Escríbanos por WhatsApp y le atendemos.",
            409,
        )
    ejecutivo = await db.get(Usuario, empresa.propietario_id)
    if ejecutivo is None or ejecutivo.estado != EstadoUsuario.ACTIVO:
        raise APIError(
            "sin_ejecutivo_disponible",
            "No hay ejecutivos disponibles para atender la reserva.",
            409,
        )

    # El contacto del formulario queda como contacto principal si la empresa no tenía.
    from sqlalchemy.orm import selectinload

    from app.models.empresas import Contacto, Empresa

    recargada = await db.scalar(
        select(Empresa).options(selectinload(Empresa.contactos)).where(Empresa.id == empresa.id)
    )
    if recargada is not None and not recargada.contactos:
        db.add(
            Contacto(
                empresa_id=empresa.id,
                nombre=datos.contacto_nombre.strip(),
                cargo=datos.contacto_cargo,
                correo=empresa.correo,
                whatsapp=empresa.whatsapp,
                principal=True,
            )
        )
        await db.flush()

    # 2. Cantidad exacta por paquete (docs/07).
    await _validar_paquetes(db, evento, datos.stands)

    # 3. Bloqueo de los stands en una sola transacción; gana uno si hay carrera (RNF-01).
    operacion = await service.confirmar_reserva(
        db,
        datos=schemas.PeticionConfirmarReserva(
            empresa_id=empresa.id,
            stands=[
                schemas.LineaStand(stand_id=linea.stand_id, paquete_id=linea.paquete_id)
                for linea in datos.stands
            ],
            origen=Origen.WEB,
            token_sesion=datos.token_sesion,
            ejecutivo_id=ejecutivo.id,
        ),
        evento=evento,
        actor=Actor.EMPRESA,
    )

    codigos = []
    for linea in operacion.stands:
        stand = await db.get(Stand, linea.stand_id)
        if stand:
            codigos.append(stand.codigo)

    # 4. Seguimiento: la constancia generada es seguimiento, no un estado (docs/07).
    from app.core.security import ahora

    db.add(
        Seguimiento(
            evento_id=evento.id,
            empresa_id=empresa.id,
            tipo=TipoSeguimiento.CONSTANCIA,
            resultado=f"Reserva web confirmada, código {operacion.codigo}",
            actor_id=None,
            fecha=ahora().isoformat(),
            oculto=False,
        )
    )

    # 5. Constancia en PDF si hay plantilla oficial publicada; si no, la reserva sigue.
    constancia = None
    plantillas = await plantillas_repo.listar(
        db, evento_id=evento.id, tipo="constancia", solo_publicadas=True
    )
    if plantillas:
        version = next((v for v in plantillas[0].versiones if v.estado.value == "publicada"), None)
        if version is not None:
            from app.modules.documents.schemas import LineaDocumento, PeticionGenerarDocumento

            documento, _pdf = await documentos_service.generar_documento(
                db,
                datos=PeticionGenerarDocumento(
                    plantilla_version_id=version.id,
                    empresa_id=empresa.id,
                    operacion_id=operacion.id,
                    stands=[
                        LineaDocumento(stand_id=linea.stand_id, paquete_id=linea.paquete_id)
                        for linea in operacion.stands
                        if linea.activo
                    ],
                ),
                actor=None,
                evento=evento,
            )
            from app.modules.documents import schemas as documentos_schemas

            enlace = await documentos_service.crear_enlace_temporal(
                db,
                datos=documentos_schemas.PeticionCrearEnlace(
                    tipo="constancia", recurso=f"documento:{documento.id}", validez_horas=72
                ),
                actor=None,
                evento=evento,
            )
            constancia = {
                "documento_id": str(documento.id),
                "url": f"/v1/public/enlaces/{enlace.token}",
                "vence_en": enlace.vence_en,
            }

    # 6. Aviso al ejecutivo con los datos de la empresa (docs/05 §1.6).
    db.add(
        Notificacion(
            usuario_id=ejecutivo.id,
            tipo="reserva_web",
            titulo="Nueva reserva web",
            detalle=(
                f"{empresa.razon_social} reservó {', '.join(codigos)} · "
                f"código {operacion.codigo} · contacto {datos.contacto_nombre}"
            ),
            recurso=f"operacion:{operacion.id}",
        )
    )
    await db.commit()

    # 7. Correo de confirmación a la empresa, si no está excluida (RF-07).
    confirmacion_enviada = False
    if empresa.correo and not await outbound_service.esta_excluido(
        db, correo=empresa.correo, whatsapp=empresa.whatsapp
    ):
        from app.models.documentos import Envio
        from app.models.enums import EstadoEnvio

        envio = Envio(
            evento_id=evento.id,
            empresa_id=empresa.id,
            tipo="confirmacion_reserva",
            destinatario=empresa.correo,
            estado=EstadoEnvio.EN_COLA,
            intentos=0,
        )
        db.add(envio)
        await db.flush()
        await outbound_service._intentar_envio(
            db,
            envio=envio,
            destinatario=empresa.correo,
            asunto=f"Reserva confirmada · {operacion.codigo} · EXPOINCO",
            cuerpo=(
                f"Estimados {empresa.razon_social}:\n\n"
                f"Su reserva de los stands {', '.join(codigos)} quedó registrada con el código "
                f"{operacion.codigo}. Su ejecutivo asignado es "
                f"{ejecutivo.nombre or ejecutivo.correo}.\n\n"
                f"Atentamente,\nEMC Producciones · {REMITENTE_EMC}"
            ),
        )
        confirmacion_enviada = envio.estado == EstadoEnvio.ENVIADO
        await db.commit()

    # 8. wa.me del ejecutivo asignado con el texto de docs/05 §1.8 (RF-15).
    texto = (
        f"Hola, realicé mi reserva de los stands {', '.join(codigos)}, "
        f"código {operacion.codigo}, soy la empresa {empresa.razon_social}"
    )
    return {
        "codigo": operacion.codigo,
        "operacion_id": str(operacion.id),
        "empresa_id": str(empresa.id),
        "empresa_creada": creada,
        "stands": codigos,
        "estado_web": "reservado",
        "total_referencial": str(Decimal(operacion.total)),
        "ejecutivo": {
            "nombre": ejecutivo.nombre or "",
            "whatsapp": ejecutivo.whatsapp or "",
        },
        "constancia": constancia,
        "confirmacion_enviada": confirmacion_enviada,
        "whatsapp_url": enlace_whatsapp(ejecutivo.whatsapp or "", texto),
        "texto_whatsapp": texto,
        "origen_ip_registrada": bool(ip),
    }
