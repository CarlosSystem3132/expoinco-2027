"""Paquetes Básico, Oro, Platino y Diamante. Los edita el Admin (RF-05, docs/11 §11.4)."""

import uuid

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import APIError, error_conflicto, error_no_encontrado
from app.models.catalogo import Paquete, PaqueteBeneficio
from app.models.usuarios import Usuario
from app.modules.audit import service as auditoria
from app.modules.packages import repository


def _reemplazar_beneficios(paquete: Paquete, beneficios) -> None:
    paquete.beneficios.clear()
    for posicion, beneficio in enumerate(beneficios):
        paquete.beneficios.append(
            PaqueteBeneficio(
                posicion_stand=beneficio.posicion_stand,
                texto=beneficio.texto.strip(),
                orden=beneficio.orden or posicion,
            )
        )


async def _recargar(db: AsyncSession, paquete_id: uuid.UUID) -> Paquete:
    """Recarga el paquete con sus beneficios: en asíncrono no se cargan solos."""
    paquete = await repository.buscar(db, paquete_id)
    if paquete is None:  # pragma: no cover - acaba de escribirse en esta transacción
        raise error_no_encontrado("Paquete")
    return paquete


async def crear_paquete(
    db: AsyncSession, *, datos, actor: Usuario, evento_id: uuid.UUID
) -> Paquete:
    if await repository.buscar_por_nombre(db, evento_id=evento_id, nombre=datos.nombre):
        raise error_conflicto("paquete_duplicado", f"Ya existe el paquete {datos.nombre}.")

    paquete = Paquete(
        evento_id=evento_id,
        nombre=datos.nombre.strip(),
        descripcion=datos.descripcion,
        precio=datos.precio,
        stands_incluidos=datos.stands_incluidos,
        aplica_a=datos.aplica_a,
        activo=datos.activo,
        orden=datos.orden,
    )
    _reemplazar_beneficios(paquete, datos.beneficios)
    db.add(paquete)
    try:
        await db.flush()
    except IntegrityError:
        await db.rollback()
        raise error_conflicto(
            "paquete_duplicado", f"Ya existe el paquete {datos.nombre}."
        ) from None
    auditoria.anotar(
        db,
        actor=actor,
        accion="crear_paquete",
        entidad="paquete",
        entidad_id=paquete.id,
        despues=paquete,
        evento_id=evento_id,
    )
    await db.commit()
    return await _recargar(db, paquete.id)


async def editar_paquete(
    db: AsyncSession, *, paquete_id: uuid.UUID, datos, actor: Usuario
) -> Paquete:
    paquete = await repository.buscar(db, paquete_id)
    if paquete is None:
        raise error_no_encontrado("Paquete")

    antes = auditoria.instantanea(paquete)
    cambios = datos.model_dump(exclude_unset=True, exclude={"beneficios"})
    beneficios = datos.beneficios
    for campo, valor in cambios.items():
        setattr(paquete, campo, valor)
    if beneficios is not None:
        _reemplazar_beneficios(paquete, beneficios)
    auditoria.anotar(
        db,
        actor=actor,
        accion="editar_paquete",
        entidad="paquete",
        entidad_id=paquete.id,
        antes=antes,
        despues=paquete,
    )
    await db.commit()
    return await _recargar(db, paquete_id)


async def desactivar_paquete(db: AsyncSession, *, paquete_id: uuid.UUID, actor: Usuario) -> Paquete:
    """Con ventas no se elimina nunca: se desactiva (docs/03)."""
    paquete = await repository.buscar(db, paquete_id)
    if paquete is None:
        raise error_no_encontrado("Paquete")
    antes = auditoria.instantanea(paquete)
    paquete.activo = False
    auditoria.anotar(
        db,
        actor=actor,
        accion="desactivar_paquete",
        entidad="paquete",
        entidad_id=paquete.id,
        antes=antes,
        despues=paquete,
    )
    await db.commit()
    return await _recargar(db, paquete_id)


async def eliminar_paquete(db: AsyncSession, *, paquete_id: uuid.UUID, actor: Usuario) -> None:
    paquete = await repository.buscar(db, paquete_id)
    if paquete is None:
        raise error_no_encontrado("Paquete")
    if await repository.tiene_ventas(db, paquete_id):
        raise APIError(
            "paquete_con_ventas",
            "Este paquete tiene ventas registradas: no se elimina, se desactiva.",
            409,
        )
    antes = auditoria.instantanea(paquete)
    await db.delete(paquete)
    auditoria.anotar(
        db,
        actor=actor,
        accion="eliminar_paquete",
        entidad="paquete",
        entidad_id=paquete_id,
        antes=antes,
    )
    await db.commit()


async def reordenar(db: AsyncSession, *, orden: list[uuid.UUID], actor: Usuario) -> None:
    for posicion, paquete_id in enumerate(orden):
        paquete = await repository.buscar(db, paquete_id)
        if paquete is not None:
            paquete.orden = posicion
    auditoria.anotar(
        db,
        actor=actor,
        accion="reordenar_paquetes",
        entidad="paquete",
        despues={"orden": [str(x) for x in orden]},
    )
    await db.commit()
