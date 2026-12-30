"""Dependencias de FastAPI: usuario actual, roles y evento activo (RNF-03)."""
import uuid
from typing import Annotated

from fastapi import Depends, Header
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.db import get_db
from app.core.errors import APIError, error_no_autenticado, error_prohibido
from app.core.security import decodificar_access_token
from app.models.enums import EstadoUsuario, Rol
from app.models.evento import Evento
from app.models.usuarios import Usuario

DBSesion = Annotated[AsyncSession, Depends(get_db)]


async def usuario_actual(
    db: DBSesion,
    authorization: Annotated[str | None, Header()] = None,
) -> Usuario:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise error_no_autenticado("Falta la cabecera de autenticación.")
    token = authorization.split(" ", 1)[1].strip()
    carga = decodificar_access_token(token)
    try:
        usuario_id = uuid.UUID(carga["sub"])
    except (KeyError, ValueError):
        raise error_no_autenticado("Token inválido.")

    usuario = await db.get(Usuario, usuario_id)
    if usuario is None:
        raise error_no_autenticado("El usuario ya no existe.")
    if usuario.estado != EstadoUsuario.ACTIVO:
        # Bloquear o desactivar a un usuario cierra el acceso de inmediato (docs/06).
        raise error_no_autenticado("La cuenta no está activa.")
    return usuario


UsuarioActual = Annotated[Usuario, Depends(usuario_actual)]


def exigir_roles(*roles: Rol):
    """La API valida permisos; ocultar un botón no es seguridad (AGENTS.md)."""

    def _dependencia(usuario: UsuarioActual) -> Usuario:
        if usuario.rol not in roles:
            raise error_prohibido(
                "Esta operación exige el rol: " + ", ".join(r.value for r in roles) + "."
            )
        return usuario

    return _dependencia


SoloAdmin = Annotated[Usuario, Depends(exigir_roles(Rol.ADMIN))]
AdminOEjecutivo = Annotated[Usuario, Depends(exigir_roles(Rol.ADMIN, Rol.EJECUTIVO))]


async def evento_activo(db: DBSesion) -> Evento:
    """Evento en curso. El modelo guarda el evento para otras ferias futuras (docs/01)."""
    evento = await db.scalar(select(Evento).where(Evento.activo.is_(True)).limit(1))
    if evento is None:
        raise APIError(
            "sin_evento_activo",
            "No hay un evento activo configurado. Créelo desde el panel de administración.",
            409,
        )
    return evento


EventoActivo = Annotated[Evento, Depends(evento_activo)]


def secreto_tareas_valido(x_secreto_tareas: Annotated[str | None, Header()] = None) -> None:
    """Solo el programador externo puede llamar a /v1/internal/* (docs/06)."""
    esperado = get_settings().secreto_tareas
    if not esperado or not x_secreto_tareas or x_secreto_tareas != esperado:
        raise error_prohibido("Secreto de tareas inválido.")
