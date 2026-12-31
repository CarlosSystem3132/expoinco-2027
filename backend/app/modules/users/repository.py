"""Acceso a datos de usuarios."""

import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.enums import EstadoUsuario, Rol
from app.models.usuarios import Usuario


async def listar(
    db: AsyncSession,
    *,
    rol: Rol | None = None,
    estado: EstadoUsuario | None = None,
    limite: int = 100,
    desplazamiento: int = 0,
) -> list[Usuario]:
    consulta = select(Usuario).order_by(Usuario.correo)
    if rol:
        consulta = consulta.where(Usuario.rol == rol)
    if estado:
        consulta = consulta.where(Usuario.estado == estado)
    return list(
        (await db.scalars(consulta.limit(min(limite, 200)).offset(max(desplazamiento, 0)))).all()
    )


async def contar(db: AsyncSession, *, rol: Rol | None = None) -> int:
    consulta = select(func.count()).select_from(Usuario)
    if rol:
        consulta = consulta.where(Usuario.rol == rol)
    return int(await db.scalar(consulta) or 0)


async def buscar(db: AsyncSession, usuario_id: uuid.UUID) -> Usuario | None:
    return await db.get(Usuario, usuario_id)


async def buscar_por_correo(db: AsyncSession, correo: str) -> Usuario | None:
    return await db.scalar(select(Usuario).where(Usuario.correo == correo.strip().lower()))


async def ejecutivos_activos(db: AsyncSession) -> list[Usuario]:
    consulta = (
        select(Usuario)
        .where(Usuario.rol == Rol.EJECUTIVO, Usuario.estado == EstadoUsuario.ACTIVO)
        .order_by(Usuario.creado_en)
    )
    return list((await db.scalars(consulta)).all())
