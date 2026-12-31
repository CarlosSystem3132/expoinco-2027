"""Cartera de empresas: altas, edición, duplicados, asignación y seguimiento.

Reglas de docs/07 «Empresas y cartera» aplicadas aquí:

- Duplicado = coincide correo O WhatsApp: la empresa no se guarda (alta, edición, CSV,
  web y ChatBot).
- Estado: activa o descartada. «Nuevo» = sin seguimiento.
- Reserva web de una empresa existente: se vincula a ella sin crear otra; si los datos
  apuntan a dos empresas distintas, se rechaza y se pide contactar por WhatsApp.
- Asignación equitativa con sus excepciones; el Admin puede dejar sin asignar.
- El ejecutivo ve y opera solo su cartera; el Admin, todas.
- «Limpiar seguimiento» (Admin, o ejecutivo en sus empresas) oculta registros; no borra
  auditoría ni ventas.
"""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import APIError, error_conflicto, error_no_encontrado, error_prohibido
from app.core.security import ahora
from app.models.empresas import Contacto, Empresa, Seguimiento
from app.models.enums import EstadoEmpresa, EstadoUsuario, Origen, Rol
from app.models.evento import Evento
from app.models.usuarios import Usuario
from app.modules.assignment import service as asignacion
from app.modules.audit import service as auditoria
from app.modules.companies import repository
from app.modules.duplicates import service as duplicados


def exigir_propiedad(usuario: Usuario, empresa: Empresa) -> None:
    """El ejecutivo solo opera su cartera; el Admin, todas (docs/07)."""
    if usuario.rol == Rol.ADMIN:
        return
    if empresa.propietario_id != usuario.id:
        raise error_prohibido("Esta empresa pertenece a otro ejecutivo o no está asignada.")


async def resolver_rubro_id(db: AsyncSession, *, rubro: str | None) -> uuid.UUID | None:
    """Resuelve un rubro (UUID o nombre) del formulario web al `rubro_id` del catálogo."""
    if not rubro or not rubro.strip():
        return None
    texto = rubro.strip()
    from sqlalchemy import func, select

    from app.models.evento import Rubro

    try:
        rubro_uuid = uuid.UUID(texto)
    except ValueError:
        rubro_uuid = None
    if rubro_uuid is not None:
        return await db.scalar(select(Rubro.id).where(Rubro.id == rubro_uuid))
    return await db.scalar(select(Rubro.id).where(func.lower(Rubro.nombre) == texto.lower()))


async def _validar_duplicado(
    db: AsyncSession,
    *,
    evento_id: uuid.UUID,
    correo: str | None,
    whatsapp: str | None,
    excluir_id: uuid.UUID | None = None,
) -> None:
    encontrados = await duplicados.buscar_duplicado(
        db, evento_id=evento_id, correo=correo, whatsapp=whatsapp, excluir_id=excluir_id
    )
    if encontrados:
        coincide_correo = any(d.coincide_correo for d in encontrados)
        coincide_whatsapp = any(d.coincide_whatsapp for d in encontrados)
        que = []
        if coincide_correo:
            que.append("el correo")
        if coincide_whatsapp:
            que.append("el WhatsApp")
        raise error_conflicto(
            "empresa_duplicada",
            f"Ya existe una empresa registrada con {' y '.join(que)}.",
            {"coincide_correo": coincide_correo, "coincide_whatsapp": coincide_whatsapp},
        )


async def crear_empresa(db: AsyncSession, *, datos, evento: Evento, actor: Usuario) -> Empresa:
    """Alta con detección de duplicados y asignación según el rol (docs/07, RF-50, RF-29)."""
    await _validar_duplicado(db, evento_id=evento.id, correo=datos.correo, whatsapp=datos.whatsapp)

    if actor.rol == Rol.EJECUTIVO:
        # Excepción: registro por el propio ejecutivo (queda en su cartera).
        propietario_id = actor.id
    elif datos.sin_asignar:
        # Facultad del Admin: dejar sin asignar.
        propietario_id = None
    elif datos.ejecutivo_id is not None:
        elegido = await db.get(Usuario, datos.ejecutivo_id)
        if (
            elegido is None
            or elegido.rol != Rol.EJECUTIVO
            or elegido.estado != EstadoUsuario.ACTIVO
        ):
            raise error_no_encontrado("Ejecutivo activo")
        propietario_id = elegido.id  # Excepción: elección del Admin.
    else:
        elegido = await asignacion.elegir_ejecutivo(db, evento_id=evento.id)
        propietario_id = elegido.id if elegido else None

    empresa = Empresa(
        evento_id=evento.id,
        razon_social=datos.razon_social.strip(),
        nit=datos.nit,
        rubro_id=datos.rubro_id,
        correo=datos.correo.strip() if datos.correo else None,
        whatsapp=datos.whatsapp,
        correo_normalizado=duplicados.normalizar_correo(datos.correo),
        whatsapp_normalizado=datos.whatsapp,
        telefono=datos.telefono,
        pais=datos.pais.strip(),
        departamento=datos.departamento,
        ciudad=datos.ciudad,
        propietario_id=propietario_id,
        origen=datos.origen,
        estado=EstadoEmpresa.ACTIVA,
    )
    await repository.crear(db, empresa)
    await db.flush()

    if datos.contacto_nombre:
        await repository.crear_contacto(
            db,
            Contacto(
                empresa_id=empresa.id,
                nombre=datos.contacto_nombre.strip(),
                cargo=datos.contacto_cargo,
                correo=empresa.correo,
                whatsapp=empresa.whatsapp,
                principal=True,
            ),
        )
    auditoria.anotar(
        db,
        actor=actor,
        accion="crear_empresa",
        entidad="empresa",
        entidad_id=empresa.id,
        despues=empresa,
        evento_id=evento.id,
    )
    await db.commit()
    # Se recarga con los contactos: en asíncrono las relaciones no se cargan solas.
    recargada = await repository.buscar(db, empresa.id)
    if recargada is None:  # pragma: no cover - existe en esta transacción
        raise error_no_encontrado("Empresa")
    return recargada


async def editar_empresa(
    db: AsyncSession, *, empresa_id: uuid.UUID, datos, actor: Usuario
) -> Empresa:
    empresa = await repository.buscar(db, empresa_id)
    if empresa is None:
        raise error_no_encontrado("Empresa")
    exigir_propiedad(actor, empresa)

    cambios = datos.model_dump(exclude_unset=True)
    if "estado" in cambios and actor.rol != Rol.ADMIN:
        raise error_prohibido("Solo el Admin cambia el estado de una empresa.")
    if "correo" in cambios or "whatsapp" in cambios:
        await _validar_duplicado(
            db,
            evento_id=empresa.evento_id,
            correo=cambios.get("correo", empresa.correo),
            whatsapp=cambios.get("whatsapp", empresa.whatsapp),
            excluir_id=empresa.id,
        )

    antes = auditoria.instantanea(empresa)
    for campo, valor in cambios.items():
        setattr(empresa, campo, valor)
    if "correo" in cambios:
        empresa.correo_normalizado = duplicados.normalizar_correo(empresa.correo)
    if "whatsapp" in cambios:
        empresa.whatsapp_normalizado = empresa.whatsapp
    auditoria.anotar(
        db,
        actor=actor,
        accion="editar_empresa",
        entidad="empresa",
        entidad_id=empresa.id,
        antes=antes,
        despues=empresa,
    )
    await db.commit()
    return empresa


async def descartar_empresa(
    db: AsyncSession, *, empresa_id: uuid.UUID, motivo: str, actor: Usuario
) -> Empresa:
    """Descartada con motivo. Solo el Admin (docs/03 «Empresas», docs/07)."""
    empresa = await repository.buscar(db, empresa_id)
    if empresa is None:
        raise error_no_encontrado("Empresa")
    if actor.rol != Rol.ADMIN:
        raise error_prohibido("Solo el Admin descarta empresas.")
    antes = auditoria.instantanea(empresa)
    empresa.estado = EstadoEmpresa.DESCARTADA
    empresa.motivo_descarte = motivo.strip()
    auditoria.anotar(
        db,
        actor=actor,
        accion="descartar_empresa",
        entidad="empresa",
        entidad_id=empresa.id,
        antes=antes,
        despues=empresa,
        motivo=motivo,
    )
    await db.commit()
    return empresa


async def reasignar_empresa(
    db: AsyncSession, *, empresa_id: uuid.UUID, ejecutivo_id: uuid.UUID | None, actor: Usuario
) -> Empresa:
    """El Admin reasigna a otro ejecutivo o deja sin asignar (docs/07)."""
    if actor.rol != Rol.ADMIN:
        raise error_prohibido("Solo el Admin reasigna empresas.")
    empresa = await repository.buscar(db, empresa_id)
    if empresa is None:
        raise error_no_encontrado("Empresa")
    if ejecutivo_id is not None:
        elegido = await db.get(Usuario, ejecutivo_id)
        if (
            elegido is None
            or elegido.rol != Rol.EJECUTIVO
            or elegido.estado != EstadoUsuario.ACTIVO
        ):
            raise error_no_encontrado("Ejecutivo activo")
    antes = auditoria.instantanea(empresa)
    empresa.propietario_id = ejecutivo_id
    auditoria.anotar(
        db,
        actor=actor,
        accion="reasignar_empresa",
        entidad="empresa",
        entidad_id=empresa.id,
        antes=antes,
        despues=empresa,
    )
    await db.commit()
    return empresa


async def limpiar_seguimiento(db: AsyncSession, *, empresa_id: uuid.UUID, actor: Usuario) -> int:
    """Oculta los registros de seguimiento; no borra auditoría ni ventas (docs/07)."""
    empresa = await repository.buscar(db, empresa_id)
    if empresa is None:
        raise error_no_encontrado("Empresa")
    exigir_propiedad(actor, empresa)
    ocultos = await repository.ocultar_seguimiento(db, empresa_id=empresa_id)
    auditoria.anotar(
        db,
        actor=actor,
        accion="limpiar_seguimiento",
        entidad="empresa",
        entidad_id=empresa_id,
        motivo=f"{ocultos} registros ocultados",
    )
    await db.commit()
    return ocultos


async def registrar_seguimiento(
    db: AsyncSession, *, empresa_id: uuid.UUID, datos, actor: Usuario
) -> Seguimiento:
    empresa = await repository.buscar(db, empresa_id)
    if empresa is None:
        raise error_no_encontrado("Empresa")
    exigir_propiedad(actor, empresa)
    registro = Seguimiento(
        evento_id=empresa.evento_id,
        empresa_id=empresa_id,
        tipo=datos.tipo,
        resultado=datos.resultado,
        actor_id=actor.id,
        fecha=ahora().isoformat(),
        oculto=False,
    )
    await repository.registrar_seguimiento(db, registro)
    auditoria.anotar(
        db,
        actor=actor,
        accion="registrar_seguimiento",
        entidad="empresa",
        entidad_id=empresa_id,
        despues={"tipo": datos.tipo.value},
    )
    await db.commit()
    return registro


async def ficha_empresa(db: AsyncSession, *, empresa_id: uuid.UUID, actor: Usuario) -> dict:
    empresa = await repository.buscar(db, empresa_id)
    if empresa is None:
        raise error_no_encontrado("Empresa")
    exigir_propiedad(actor, empresa)
    seguimiento = await repository.listar_seguimiento(db, empresa_id=empresa_id)
    ventas = await repository.ventas_de_empresa(db, empresa_id=empresa_id)
    return {
        "empresa": empresa,
        "seguimiento": seguimiento,
        "ventas": ventas,
        "sin_seguimiento": not any(not s.oculto for s in seguimiento),
    }


async def vincular_o_crear_para_reserva(
    db: AsyncSession, *, evento: Evento, datos, origen: Origen
) -> tuple[Empresa, bool]:
    """Regla de docs/07 para reservas web, ChatBot y botón flotante (la usará B4).

    - Sin coincidencias: se crea la empresa con asignación equitativa.
    - Coincide con una sola: se vincula a ella sin crear otra; conserva su propietario y,
      si no tiene, se le asigna uno por equidad (docs/05 §1.5).
    - Los datos apuntan a dos empresas distintas: se rechaza y se pide contactar por
      WhatsApp.
    Devuelve (empresa, creada).
    """
    encontrados = await duplicados.buscar_duplicado(
        db, evento_id=evento.id, correo=datos.correo, whatsapp=datos.whatsapp
    )
    if len(encontrados) > 1:
        raise APIError(
            "empresa_duplicada_multiple",
            "Los datos corresponden a más de una empresa registrada. "
            "Comuníquese por WhatsApp para continuar con su reserva.",
            409,
            {"empresas": len(encontrados)},
        )

    if len(encontrados) == 1:
        empresa = encontrados[0].empresa
        if empresa.propietario_id is None:
            elegido = await asignacion.elegir_ejecutivo(db, evento_id=evento.id)
            empresa.propietario_id = elegido.id if elegido else None
        return empresa, False

    elegido = await asignacion.elegir_ejecutivo(db, evento_id=evento.id)
    empresa = Empresa(
        evento_id=evento.id,
        razon_social=datos.razon_social.strip(),
        nit=getattr(datos, "nit", None),
        rubro_id=getattr(datos, "rubro_id", None),
        correo=datos.correo.strip() if datos.correo else None,
        whatsapp=datos.whatsapp,
        correo_normalizado=duplicados.normalizar_correo(datos.correo),
        whatsapp_normalizado=datos.whatsapp,
        telefono=getattr(datos, "telefono", None),
        pais=datos.pais.strip(),
        departamento=getattr(datos, "departamento", None),
        ciudad=getattr(datos, "ciudad", None),
        propietario_id=elegido.id if elegido else None,
        origen=origen,
        estado=EstadoEmpresa.ACTIVA,
    )
    await repository.crear(db, empresa)
    await db.flush()
    return empresa, True
