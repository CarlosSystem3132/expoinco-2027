"""Formularios de contacto del sitio: botón flotante y formulario corto del chat.

docs/05 §2 y §3, RF-15: formulario con consulta → detección de duplicado → ejecutivo
propietario o asignación equitativa → origen `whatsapp_web` o `chat` → aviso en panel y
app → respuesta con el enlace `wa.me` del ejecutivo asignado, texto y código de referencia.
Sin números fijos ni API de WhatsApp.
"""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import APIError
from app.models.empresas import Contacto
from app.models.enums import EstadoUsuario, Origen
from app.models.evento import Evento
from app.models.usuarios import Notificacion, Usuario
from app.modules.audit import service as auditoria
from app.modules.companies import schemas as empresas_schemas
from app.modules.companies import service as empresas_service
from app.modules.reservations.web_service import enlace_whatsapp


async def registrar_contacto_web(db: AsyncSession, *, datos, evento: Evento) -> dict:
    """Alta o vinculación de la empresa + aviso al ejecutivo + enlace `wa.me` (RF-15)."""
    origen = Origen.WHATSAPP_WEB if datos.origen == "whatsapp_web" else Origen.CHAT
    rubro_id = await empresas_service.resolver_rubro_id(db, rubro=datos.rubro)
    datos_empresa = empresas_schemas.PeticionCrearEmpresa(
        razon_social=datos.empresa,
        rubro_id=rubro_id,
        correo=datos.correo,
        whatsapp=datos.whatsapp,
        telefono=datos.telefono,
        pais=datos.pais,
        contacto_nombre=datos.contacto_nombre,
        contacto_cargo=None,
        origen=origen,
    )
    empresa, creada = await empresas_service.vincular_o_crear_para_reserva(
        db, evento=evento, datos=datos_empresa, origen=origen
    )
    if not empresa.propietario_id:
        raise APIError(
            "sin_ejecutivo_disponible",
            "No hay ejecutivos disponibles. Escríbanos más tarde.",
            409,
        )
    ejecutivo = await db.get(Usuario, empresa.propietario_id)
    if ejecutivo is None or ejecutivo.estado != EstadoUsuario.ACTIVO or not ejecutivo.whatsapp:
        raise APIError(
            "sin_ejecutivo_disponible",
            "No hay ejecutivos disponibles. Escríbanos más tarde.",
            409,
        )

    referencia = f"REF-{empresa.id.hex[:6].upper()}"
    if datos.contacto_nombre and creada:
        db.add(
            Contacto(
                empresa_id=empresa.id,
                nombre=datos.contacto_nombre.strip(),
                correo=empresa.correo,
                whatsapp=empresa.whatsapp,
                principal=True,
            )
        )
    db.add(
        Notificacion(
            usuario_id=ejecutivo.id,
            tipo="contacto_web",
            titulo="Nueva consulta desde la web",
            detalle=(
                f"{empresa.razon_social} · {origen.value} · "
                f"consulta: {datos.consulta or 'sin texto'} · referencia {referencia}"
            ),
            recurso=f"empresa:{empresa.id}",
        )
    )
    auditoria.anotar(
        db,
        actor=None,
        accion="contacto_web",
        entidad="empresa",
        entidad_id=empresa.id,
        despues={"origen": origen.value, "referencia": referencia},
        evento_id=evento.id,
    )
    await db.commit()

    texto = (
        f"Hola, soy la empresa {empresa.razon_social}. Mi consulta: "
        f"{datos.consulta or 'quiero información sobre los stands'}. Referencia {referencia}"
    )
    return {
        "empresa_id": str(empresa.id),
        "empresa_creada": creada,
        "origen": origen.value,
        "referencia": referencia,
        "ejecutivo": {"nombre": ejecutivo.nombre or "", "whatsapp": ejecutivo.whatsapp},
        "whatsapp_url": enlace_whatsapp(ejecutivo.whatsapp, texto),
        "texto_whatsapp": texto,
        "texto_boton_abrir_whatsapp": "Abrir WhatsApp",
    }
