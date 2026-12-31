"""Alertas, notificaciones y comunicados (RF-27, docs/03 «Notificaciones»)."""

import uuid

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import error_no_encontrado, error_prohibido
from app.models.enums import EstadoUsuario, Rol
from app.models.usuarios import Notificacion, Usuario
from app.modules.audit import service as auditoria


async def listar(
    db: AsyncSession, *, usuario: Usuario, solo_no_leidas: bool = False, limite: int = 100
) -> list[Notificacion]:
    consulta = (
        select(Notificacion)
        .where(Notificacion.usuario_id == usuario.id)
        .order_by(Notificacion.creado_en.desc())
        .limit(min(limite, 300))
    )
    if solo_no_leidas:
        consulta = consulta.where(Notificacion.leida.is_(False))
    return list((await db.scalars(consulta)).all())


async def contador(db: AsyncSession, *, usuario: Usuario) -> dict:
    """Contador de alertas para la campana del panel y la app (RF-27)."""
    no_leidas = int(
        await db.scalar(
            select(func.count())
            .select_from(Notificacion)
            .where(Notificacion.usuario_id == usuario.id, Notificacion.leida.is_(False))
        )
        or 0
    )
    return {"no_leidas": no_leidas}


async def marcar_leida(
    db: AsyncSession, *, notificacion_id: uuid.UUID, usuario: Usuario
) -> Notificacion:
    notificacion = await db.get(Notificacion, notificacion_id)
    if notificacion is None or notificacion.usuario_id != usuario.id:
        raise error_no_encontrado("Notificación")
    notificacion.leida = True
    await db.commit()
    return notificacion


async def marcar_todas(db: AsyncSession, *, usuario: Usuario) -> dict:
    from typing import Any, cast

    from sqlalchemy import CursorResult

    resultado = await db.execute(
        update(Notificacion)
        .where(Notificacion.usuario_id == usuario.id, Notificacion.leida.is_(False))
        .values(leida=True)
    )
    await db.commit()
    return {"marcadas": cast(CursorResult[Any], resultado).rowcount or 0}


async def crear_comunicado(db: AsyncSession, *, datos, actor: Usuario) -> dict:
    """Comunicado del Admin: a todos los ejecutivos activos o a uno (docs/03, RF-11)."""
    if actor.rol != Rol.ADMIN:
        raise error_prohibido("Solo el Admin publica comunicados.")
    if datos.destino == "todos":
        destinatarios = (
            await db.scalars(
                select(Usuario).where(
                    Usuario.rol == Rol.EJECUTIVO, Usuario.estado == EstadoUsuario.ACTIVO
                )
            )
        ).all()
    else:
        uno = await db.get(Usuario, uuid.UUID(datos.destino))
        if uno is None or uno.rol != Rol.EJECUTIVO:
            raise error_no_encontrado("Ejecutivo")
        destinatarios = [uno]
    if not destinatarios:
        raise error_no_encontrado("Ejecutivos activos")

    for destinatario in destinatarios:
        db.add(
            Notificacion(
                usuario_id=destinatario.id,
                tipo="comunicado",
                titulo=datos.titulo.strip(),
                detalle=(datos.detalle or "").strip() or None,
            )
        )
    auditoria.anotar(
        db,
        actor=actor,
        accion="publicar_comunicado",
        entidad="notificacion",
        despues={"titulo": datos.titulo, "destinatarios": len(destinatarios)},
    )
    await db.commit()
    return {"titulo": datos.titulo, "destinatarios": len(destinatarios)}
