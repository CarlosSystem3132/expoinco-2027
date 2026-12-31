"""Inventario de stands. Solo la API modifica stands, precios, pagos y ventas (AGENTS.md)."""

import uuid
from decimal import Decimal

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import APIError, error_conflicto, error_no_encontrado
from app.models.catalogo import Stand
from app.models.enums import EstadoStand
from app.models.usuarios import Usuario
from app.modules.audit import service as auditoria
from app.modules.stands import repository


def estado_web(stand: Stand, retenido: bool = False) -> str:
    """La web solo conoce Disponible, Reservado y Vendido (docs/07)."""
    if not stand.habilitado:
        return "inhabilitado"
    if stand.estado == EstadoStand.VENDIDO:
        return "vendido"
    if stand.estado in (EstadoStand.BLOQUEADO, EstadoStand.NEGOCIACION, EstadoStand.RESERVADO):
        return "reservado"
    return "reservado" if retenido else "disponible"


def precio_vigente(stand: Stand) -> Decimal:
    """Precio del stand: el fijo si existe, si no área por precio m² (docs/04)."""
    if stand.precio_fijo is not None:
        return Decimal(stand.precio_fijo)
    return (Decimal(stand.area) * Decimal(stand.precio_m2)).quantize(Decimal("0.01"))


async def crear_stand(db: AsyncSession, *, datos, actor: Usuario, evento_id: uuid.UUID) -> Stand:
    if await repository.buscar_por_codigo(db, evento_id=evento_id, codigo=datos.codigo):
        raise error_conflicto("codigo_duplicado", f"Ya existe el stand {datos.codigo}.")

    stand = Stand(
        evento_id=evento_id,
        codigo=datos.codigo.strip(),
        numero=datos.numero,
        sector=datos.sector.strip(),
        ubicacion=datos.ubicacion,
        area=datos.area,
        precio_m2=datos.precio_m2,
        precio_fijo=datos.precio_fijo,
        mapref=datos.mapref,
        paquete_defecto=datos.paquete_defecto_id,
        notas=datos.notas,
        estado=EstadoStand.DISPONIBLE,
        habilitado=True,
    )
    db.add(stand)
    try:
        await db.flush()
    except IntegrityError:
        await db.rollback()
        raise error_conflicto("codigo_duplicado", f"Ya existe el stand {datos.codigo}.") from None
    auditoria.anotar(
        db,
        actor=actor,
        accion="crear_stand",
        entidad="stand",
        entidad_id=stand.id,
        despues=stand,
        evento_id=evento_id,
    )
    await db.commit()
    return stand


async def crear_lote(db: AsyncSession, *, datos, actor: Usuario, evento_id: uuid.UUID):
    """Alta masiva e idempotente: los códigos existentes se omiten, no se duplican."""
    creados, omitidos, codigos_omitidos = 0, 0, []
    for item in datos.stands:
        existente = await repository.buscar_por_codigo(db, evento_id=evento_id, codigo=item.codigo)
        if existente is not None:
            omitidos += 1
            codigos_omitidos.append(item.codigo)
            continue
        db.add(
            Stand(
                evento_id=evento_id,
                codigo=item.codigo.strip(),
                numero=item.numero,
                sector=item.sector.strip(),
                ubicacion=item.ubicacion,
                area=item.area or datos.area,
                precio_m2=item.precio_m2 or datos.precio_m2,
                precio_fijo=item.precio_fijo,
                mapref=item.mapref,
                paquete_defecto=item.paquete_defecto_id,
                notas=item.notas,
                estado=EstadoStand.DISPONIBLE,
                habilitado=True,
            )
        )
        creados += 1
    auditoria.anotar(
        db,
        actor=actor,
        accion="cargar_stands",
        entidad="stand",
        despues={"creados": creados, "omitidos": omitidos},
        evento_id=evento_id,
    )
    await db.commit()
    return creados, omitidos, codigos_omitidos


async def editar_stand(db: AsyncSession, *, stand_id: uuid.UUID, datos, actor: Usuario) -> Stand:
    stand = await repository.buscar(db, stand_id)
    if stand is None:
        raise error_no_encontrado("Stand")

    # Bloqueo optimista: si otro cambió el stand, gana el primero (AGENTS.md).
    if datos.version is not None and datos.version != stand.version:
        raise error_conflicto(
            "version_desactualizada",
            "El stand cambió desde que lo leyó. Vuelva a cargarlo.",
            {"version_actual": stand.version},
        )

    if stand.estado in (EstadoStand.RESERVADO, EstadoStand.VENDIDO) and (
        datos.precio_m2 is not None or datos.precio_fijo is not None
    ):
        raise APIError(
            "precio_bloqueado",
            "El precio de un stand reservado o vendido no se edita: afecta a ventas ya cerradas.",
            409,
        )

    antes = auditoria.instantanea(stand)
    cambios = datos.model_dump(exclude_unset=True, exclude={"version"})
    if "paquete_defecto_id" in cambios:
        cambios["paquete_defecto"] = cambios.pop("paquete_defecto_id")
    for campo, valor in cambios.items():
        setattr(stand, campo, valor)
    stand.version += 1
    auditoria.anotar(
        db,
        actor=actor,
        accion="editar_stand",
        entidad="stand",
        entidad_id=stand.id,
        antes=antes,
        despues=stand,
        motivo=datos.notas,
    )
    await db.commit()
    return stand


async def habilitar_stand(
    db: AsyncSession, *, stand_id: uuid.UUID, habilitado: bool, motivo: str | None, actor: Usuario
) -> Stand:
    """Un stand inhabilitado no se ofrece, pero conserva su historial (RF-03)."""
    stand = await repository.buscar(db, stand_id)
    if stand is None:
        raise error_no_encontrado("Stand")
    if not habilitado and stand.estado != EstadoStand.DISPONIBLE:
        raise APIError(
            "stand_ocupado",
            "Solo puede inhabilitarse un stand que esté Disponible. "
            "Libérelo o cancele la venta antes.",
            409,
            {"estado_actual": stand.estado.value},
        )
    antes = auditoria.instantanea(stand)
    stand.habilitado = habilitado
    stand.version += 1
    auditoria.anotar(
        db,
        actor=actor,
        accion="habilitar_stand" if habilitado else "inhabilitar_stand",
        entidad="stand",
        entidad_id=stand.id,
        antes=antes,
        despues=stand,
        motivo=motivo,
    )
    await db.commit()
    return stand
