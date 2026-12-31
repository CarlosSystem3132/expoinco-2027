"""Altas, edición, bloqueo y restablecimiento de usuarios (RF-08, RF-18)."""

import secrets
import string
import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import APIError, error_conflicto, error_no_encontrado
from app.core.security import hash_password
from app.models.enums import EstadoUsuario, Rol
from app.models.usuarios import Usuario
from app.modules.audit import service as auditoria
from app.modules.auth import repository as sesiones_repo
from app.modules.users import repository


def generar_password(longitud: int = 14) -> str:
    alfabeto = string.ascii_letters + string.digits + "!@#$%*-"
    return "".join(secrets.choice(alfabeto) for _ in range(longitud))


async def crear_usuario(db: AsyncSession, *, datos, actor: Usuario, evento_id: uuid.UUID | None):
    if await repository.buscar_por_correo(db, datos.correo) is not None:
        raise error_conflicto(
            "correo_duplicado", "Ya existe un usuario con ese correo electrónico."
        )

    usuario = Usuario(
        correo=datos.correo.strip().lower(),
        hash=hash_password(datos.password),
        rol=datos.rol,
        whatsapp=datos.whatsapp,
        nombre=datos.nombre,
        apellido=datos.apellido,
        ci=datos.ci,
        direccion=datos.direccion,
        experiencia=datos.experiencia,
        meta_monto=datos.meta_monto,
        meta_ventas=datos.meta_ventas,
        estado=EstadoUsuario.ACTIVO,
        debe_cambiar_password=True,
        evento_id=evento_id,
    )
    db.add(usuario)
    await db.flush()
    auditoria.anotar(
        db,
        actor=actor,
        accion="crear_usuario",
        entidad="usuario",
        entidad_id=usuario.id,
        despues=usuario,
        evento_id=evento_id,
    )
    await db.commit()
    return usuario


async def editar_usuario(
    db: AsyncSession, *, usuario_id: uuid.UUID, datos, actor: Usuario
) -> Usuario:
    usuario = await repository.buscar(db, usuario_id)
    if usuario is None:
        raise error_no_encontrado("Usuario")

    antes = auditoria.instantanea(usuario)
    for campo, valor in datos.model_dump(exclude_unset=True).items():
        setattr(usuario, campo, valor)
    auditoria.anotar(
        db,
        actor=actor,
        accion="editar_usuario",
        entidad="usuario",
        entidad_id=usuario.id,
        antes=antes,
        despues=usuario,
    )
    await db.commit()
    return usuario


async def cambiar_estado(
    db: AsyncSession,
    *,
    usuario_id: uuid.UUID,
    estado: EstadoUsuario,
    motivo: str | None,
    actor: Usuario,
) -> Usuario:
    usuario = await repository.buscar(db, usuario_id)
    if usuario is None:
        raise error_no_encontrado("Usuario")
    if usuario.id == actor.id and estado != EstadoUsuario.ACTIVO:
        raise APIError(
            "no_puede_bloquearse",
            "Un administrador no puede bloquear ni desactivar su propia cuenta.",
            409,
        )

    antes = auditoria.instantanea(usuario)
    usuario.estado = estado
    if estado != EstadoUsuario.ACTIVO:
        # Bloquear o desactivar cierra las sesiones abiertas (docs/06).
        await sesiones_repo.revocar_todas(db, usuario.id)
    auditoria.anotar(
        db,
        actor=actor,
        accion="cambio_estado_usuario",
        entidad="usuario",
        entidad_id=usuario.id,
        antes=antes,
        despues=usuario,
        motivo=motivo,
    )
    await db.commit()
    return usuario


async def restablecer_password(
    db: AsyncSession, *, usuario_id: uuid.UUID, password_nueva: str | None, actor: Usuario
) -> tuple[Usuario, str]:
    usuario = await repository.buscar(db, usuario_id)
    if usuario is None:
        raise error_no_encontrado("Usuario")

    nueva = password_nueva or generar_password()
    usuario.hash = hash_password(nueva)
    usuario.debe_cambiar_password = True
    await sesiones_repo.revocar_todas(db, usuario.id)
    auditoria.anotar(
        db,
        actor=actor,
        accion="restablecer_password",
        entidad="usuario",
        entidad_id=usuario.id,
        motivo="Contraseña restablecida por administración",
    )
    await db.commit()
    return usuario, nueva


async def editar_mi_perfil(db: AsyncSession, *, usuario: Usuario, datos) -> Usuario:
    """El ejecutivo edita lo suyo; correo, rol y WhatsApp solo los cambia el Admin (docs/03)."""
    antes = auditoria.instantanea(usuario)
    for campo, valor in datos.model_dump(exclude_unset=True).items():
        setattr(usuario, campo, valor)
    auditoria.anotar(
        db,
        actor=usuario,
        accion="editar_mi_perfil",
        entidad="usuario",
        entidad_id=usuario.id,
        antes=antes,
        despues=usuario,
    )
    await db.commit()
    return usuario


async def dar_de_baja(
    db: AsyncSession,
    *,
    ejecutivo_id: uuid.UUID,
    ejecutivo_destino_id: uuid.UUID,
    motivo: str,
    actor: Usuario,
    evento_id: uuid.UUID,
) -> dict:
    """Baja de un ejecutivo con reasignación total en UNA sola operación (RF-47, docs/07).

    Reasigna cartera, bloqueos, negociaciones y tareas al ejecutivo destino; las acciones
    pendientes de su agente se descartan. Todo en la misma transacción, con auditoría.
    """
    from typing import Any, cast

    from sqlalchemy import CursorResult, update

    from app.models.agente import AccionAgente
    from app.models.empresas import Empresa
    from app.models.enums import EstadoEmpresa, FaseOperacion
    from app.models.operaciones import Operacion

    ejecutivo = await repository.buscar(db, ejecutivo_id)
    if ejecutivo is None or ejecutivo.rol != Rol.EJECUTIVO:
        raise error_no_encontrado("Ejecutivo")
    destino = await repository.buscar(db, ejecutivo_destino_id)
    if (
        destino is None
        or destino.rol != Rol.EJECUTIVO
        or destino.estado != EstadoUsuario.ACTIVO
        or destino.id == ejecutivo.id
    ):
        raise APIError(
            "destino_invalido",
            "El destino debe ser otro ejecutivo activo.",
            422,
        )

    antes = auditoria.instantanea(ejecutivo)

    # 1. El ejecutivo queda desactivado y sus sesiones, revocadas.
    ejecutivo.estado = EstadoUsuario.DESACTIVADO
    await sesiones_repo.revocar_todas(db, ejecutivo.id)

    # 2. Cartera: empresas activas pasan al destino.
    resultado_empresas = await db.execute(
        update(Empresa)
        .where(
            Empresa.evento_id == evento_id,
            Empresa.propietario_id == ejecutivo.id,
            Empresa.estado == EstadoEmpresa.ACTIVA,
        )
        .values(propietario_id=destino.id)
    )

    # 3. Bloqueos, negociaciones y reservas activas pasan al destino.
    resultado_operaciones = await db.execute(
        update(Operacion)
        .where(
            Operacion.evento_id == evento_id,
            Operacion.ejecutivo_id == ejecutivo.id,
            Operacion.fase.in_(
                [FaseOperacion.BLOQUEO, FaseOperacion.NEGOCIACION, FaseOperacion.RESERVA]
            ),
        )
        .values(ejecutivo_id=destino.id)
    )

    # 4. Las acciones pendientes de su agente se descartan (docs/07).
    resultado_acciones = await db.execute(
        update(AccionAgente)
        .where(
            AccionAgente.ejecutivo_id == ejecutivo.id,
            AccionAgente.estado.in_(["propuesta", "aprobada"]),
        )
        .values(estado="descartada")
    )

    resumen = {
        "empresas_reasignadas": cast(CursorResult[Any], resultado_empresas).rowcount or 0,
        "operaciones_reasignadas": cast(CursorResult[Any], resultado_operaciones).rowcount or 0,
        "acciones_descartadas": cast(CursorResult[Any], resultado_acciones).rowcount or 0,
    }
    auditoria.anotar(
        db,
        actor=actor,
        accion="baja_ejecutivo",
        entidad="usuario",
        entidad_id=ejecutivo.id,
        antes=antes,
        despues={"usuario": auditoria.instantanea(ejecutivo), **resumen},
        motivo=motivo,
        evento_id=evento_id,
    )
    await db.commit()
    return resumen
