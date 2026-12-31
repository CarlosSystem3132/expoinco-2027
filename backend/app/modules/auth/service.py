"""Acceso, renovación revocable, cierre de sesión y cambio de contraseña (RF-18, RNF-03)."""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.errors import APIError, error_no_autenticado
from app.core.security import (
    ahora,
    crear_access_token,
    crear_refresh_token,
    hash_password,
    hash_token,
    vencida,
    verificar_password,
)
from app.models.enums import EstadoUsuario
from app.models.usuarios import Usuario
from app.modules.audit import service as auditoria
from app.modules.auth import repository


async def iniciar_sesion(
    db: AsyncSession, *, correo: str, password: str, dispositivo: str | None = None
):
    usuario = await repository.buscar_por_correo(db, correo)
    # Mensaje idéntico exista o no el usuario: no se revela qué correos están registrados.
    if usuario is None or not verificar_password(usuario.hash, password):
        raise error_no_autenticado("Correo o contraseña incorrectos.")

    if usuario.estado != EstadoUsuario.ACTIVO:
        raise APIError(
            "cuenta_no_activa",
            "La cuenta está bloqueada o desactivada. Contacte con el administrador.",
            403,
        )

    access = crear_access_token(usuario.id, usuario.rol.value)
    refresh, hash_refresh, expira = crear_refresh_token()
    repository.crear_sesion(
        db,
        usuario_id=usuario.id,
        hash_refresh=hash_refresh,
        dispositivo=dispositivo,
        expira=expira,
    )
    usuario.ultima_conexion = ahora()
    auditoria.anotar(
        db, actor=usuario, accion="inicio_sesion", entidad="usuario", entidad_id=usuario.id
    )
    await db.commit()
    return usuario, access, refresh


async def renovar(db: AsyncSession, *, refresh_token: str):
    sesion = await repository.buscar_sesion(db, hash_token(refresh_token))
    if sesion is None or sesion.revocada or vencida(sesion.expira):
        raise error_no_autenticado("La sesión expiró o fue revocada.")

    usuario = await repository.buscar_por_id(db, sesion.usuario_id)
    if usuario is None or usuario.estado != EstadoUsuario.ACTIVO:
        raise error_no_autenticado("La cuenta no está activa.")

    # Rotación: el token usado se revoca y se entrega uno nuevo.
    repository.revocar_sesion(db, sesion)
    access = crear_access_token(usuario.id, usuario.rol.value)
    refresh, hash_refresh, expira = crear_refresh_token()
    repository.crear_sesion(
        db,
        usuario_id=usuario.id,
        hash_refresh=hash_refresh,
        dispositivo=sesion.dispositivo,
        expira=expira,
    )
    await db.commit()
    return usuario, access, refresh


async def cerrar_sesion(db: AsyncSession, *, refresh_token: str) -> None:
    sesion = await repository.buscar_sesion(db, hash_token(refresh_token))
    if sesion is not None and not sesion.revocada:
        repository.revocar_sesion(db, sesion)
        await db.commit()


async def cambiar_password(
    db: AsyncSession, *, usuario: Usuario, password_actual: str, password_nueva: str
) -> None:
    if not verificar_password(usuario.hash, password_actual):
        raise error_no_autenticado("La contraseña actual es incorrecta.")
    if verificar_password(usuario.hash, password_nueva):
        raise APIError(
            "password_repetida", "La contraseña nueva debe ser distinta de la actual.", 422
        )
    usuario.hash = hash_password(password_nueva)
    usuario.debe_cambiar_password = False
    await repository.revocar_todas(db, usuario.id)
    auditoria.anotar(
        db, actor=usuario, accion="cambio_password", entidad="usuario", entidad_id=usuario.id
    )
    await db.commit()


def minutos_de_acceso() -> int:
    return get_settings().jwt_access_minutes
