"""Altas, edición, bloqueo y restablecimiento de usuarios (RF-08, RF-18)."""
import secrets
import string
import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import APIError, error_conflicto, error_no_encontrado
from app.core.security import hash_password
from app.models.enums import EstadoUsuario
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
        db, actor=actor, accion="crear_usuario", entidad="usuario", entidad_id=usuario.id,
        despues=usuario, evento_id=evento_id,
    )
    await db.commit()
    return usuario


async def editar_usuario(db: AsyncSession, *, usuario_id: uuid.UUID, datos, actor: Usuario) -> Usuario:
    usuario = await repository.buscar(db, usuario_id)
    if usuario is None:
        raise error_no_encontrado("Usuario")

    antes = auditoria.instantanea(usuario)
    for campo, valor in datos.model_dump(exclude_unset=True).items():
        setattr(usuario, campo, valor)
    auditoria.anotar(
        db, actor=actor, accion="editar_usuario", entidad="usuario", entidad_id=usuario.id,
        antes=antes, despues=usuario,
    )
    await db.commit()
    return usuario


async def cambiar_estado(
    db: AsyncSession, *, usuario_id: uuid.UUID, estado: EstadoUsuario,
    motivo: str | None, actor: Usuario,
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
        db, actor=actor, accion="cambio_estado_usuario", entidad="usuario", entidad_id=usuario.id,
        antes=antes, despues=usuario, motivo=motivo,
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
        db, actor=actor, accion="restablecer_password", entidad="usuario", entidad_id=usuario.id,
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
        db, actor=usuario, accion="editar_mi_perfil", entidad="usuario", entidad_id=usuario.id,
        antes=antes, despues=usuario,
    )
    await db.commit()
    return usuario
