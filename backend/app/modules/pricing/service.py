"""Precio final y promociones (docs/07 «Precio final», RF-04, RF-11, RF-44).

Subtotal → promoción vigente o descuento del ejecutivo (no se suman) → total.

- El Admin define los porcentajes de descuento permitidos; el ejecutivo no puede
  superarlos ni editar el total. Mientras el Admin no los defina, el permitido es 0.
- El precio y la promoción se congelan al iniciar la negociación y rigen mientras siga
  activa, incluidas las extensiones. Si vence o se cancela, se recalcula.
- En el bloqueo el precio es referencial.
- Si hay promoción vigente aplicable, esta tiene prioridad y el descuento del ejecutivo no
  se suma ni la sustituye; sin promoción vigente, se aplica el descuento indicado
  (interpretación conservadora registrada en docs/15, Entrada 10).
"""

import uuid
from datetime import date
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import error_no_encontrado, error_prohibido
from app.models.catalogo import Promocion
from app.models.enums import Rol
from app.models.evento import Configuracion
from app.models.operaciones import Operacion
from app.models.usuarios import Usuario
from app.modules.audit import service as auditoria

CERO = Decimal("0.00")


def hoy() -> date:
    """Fecha local del evento para la vigencia de promociones (America/La_Paz)."""
    from datetime import datetime
    from zoneinfo import ZoneInfo

    from app.core.config import get_settings

    return datetime.now(ZoneInfo(get_settings().zona_horaria)).date()


def es_vigente(promocion: Promocion, *, fecha: date | None = None) -> bool:
    momento = fecha or hoy()
    if not promocion.activa:
        return False
    if promocion.desde and momento < promocion.desde:
        return False
    return not (promocion.hasta and momento > promocion.hasta)


async def listar_promociones(
    db: AsyncSession, *, evento_id: uuid.UUID, solo_vigentes: bool = False
) -> list[Promocion]:
    consulta = (
        select(Promocion)
        .where(Promocion.evento_id == evento_id)
        .order_by(Promocion.creado_en.desc())
    )
    promociones = list((await db.scalars(consulta)).all())
    if solo_vigentes:
        promociones = [p for p in promociones if es_vigente(p)]
    return promociones


async def promocion_vigente_para(
    db: AsyncSession, *, evento_id: uuid.UUID, codigos_stand: list[str]
) -> Promocion | None:
    """La promoción vigente aplicable a los stands indicados. Vacío en «stands» = todos."""
    for promocion in await listar_promociones(db, evento_id=evento_id, solo_vigentes=True):
        if not promocion.stands or not promocion.stands.strip():
            return promocion
        aplicables = {c.strip() for c in promocion.stands.split(",") if c.strip()}
        if aplicables & set(codigos_stand):
            return promocion
    return None


async def descuento_maximo_permitido(db: AsyncSession) -> Decimal:
    """Porcentaje máximo que el Admin permite a los ejecutivos. Sin definición: 0."""
    registro = await db.scalar(select(Configuracion).where(Configuracion.clave == "pagos"))
    if registro is None or not isinstance(registro.valor, dict):
        return CERO
    try:
        return Decimal(str(registro.valor.get("descuento_max_pct", 0)))
    except Exception:
        return CERO


def rebaja_de(promocion: Promocion, subtotal: Decimal) -> Decimal:
    if promocion.tipo == "porcentaje":
        return (subtotal * Decimal(promocion.valor) / Decimal("100")).quantize(Decimal("0.01"))
    return min(Decimal(promocion.valor), subtotal)


def calcular_precio_final(
    subtotal: Decimal,
    *,
    promocion: Promocion | None = None,
    descuento_pct: Decimal = CERO,
) -> tuple[Decimal, str]:
    """Devuelve (total, origen_descuento). Promoción y descuento nunca se suman (docs/07)."""
    if promocion is not None:
        rebaja = rebaja_de(promocion, subtotal)
        return (subtotal - rebaja).quantize(Decimal("0.01")), "promocion"
    if descuento_pct and descuento_pct > 0:
        rebaja = (subtotal * descuento_pct / Decimal("100")).quantize(Decimal("0.01"))
        return (subtotal - rebaja).quantize(Decimal("0.01")), "ejecutivo"
    return subtotal.quantize(Decimal("0.01")), "ninguno"


async def validar_descuento_de_ejecutivo(
    db: AsyncSession, *, usuario: Usuario, descuento_pct: Decimal
) -> None:
    """El ejecutivo no puede superar el porcentaje permitido ni editar el total (docs/07)."""
    if usuario.rol == Rol.ADMIN:
        return
    maximo = await descuento_maximo_permitido(db)
    if descuento_pct > maximo:
        raise error_prohibido(
            f"El descuento máximo permitido es {maximo} %. Solicite al Admin ampliarlo."
        )


async def editar_total(
    db: AsyncSession, *, operacion: Operacion, total: Decimal, motivo: str, actor: Usuario
) -> Operacion:
    """Solo el Admin edita el total, con motivo (docs/03 §4, docs/07)."""
    if actor.rol != Rol.ADMIN:
        raise error_prohibido("Solo el Admin edita el total de una operación.")
    antes = auditoria.instantanea(operacion)
    operacion.total = total
    operacion.motivo_ajuste = motivo.strip()
    auditoria.anotar(
        db,
        actor=actor,
        accion="editar_total",
        entidad="operacion",
        entidad_id=operacion.id,
        antes=antes,
        despues=operacion,
        motivo=motivo,
    )
    await db.commit()
    return operacion


# ------------------------------------------------------------------ promociones (Admin)


async def crear_promocion(db: AsyncSession, *, datos, actor: Usuario, evento_id: uuid.UUID):
    promocion = Promocion(
        evento_id=evento_id,
        nombre=datos.nombre.strip(),
        tipo=datos.tipo,
        valor=datos.valor,
        detalle=datos.detalle,
        stands=datos.stands,
        desde=datos.desde,
        hasta=datos.hasta,
        activa=datos.activa,
    )
    db.add(promocion)
    await db.flush()
    auditoria.anotar(
        db,
        actor=actor,
        accion="crear_promocion",
        entidad="promocion",
        entidad_id=promocion.id,
        despues=promocion,
        evento_id=evento_id,
    )
    await db.commit()
    return promocion


async def editar_promocion(db: AsyncSession, *, promocion_id: uuid.UUID, datos, actor: Usuario):
    promocion = await db.get(Promocion, promocion_id)
    if promocion is None:
        raise error_no_encontrado("Promoción")
    antes = auditoria.instantanea(promocion)
    for campo, valor in datos.model_dump(exclude_unset=True).items():
        setattr(promocion, campo, valor)
    auditoria.anotar(
        db,
        actor=actor,
        accion="editar_promocion",
        entidad="promocion",
        entidad_id=promocion.id,
        antes=antes,
        despues=promocion,
    )
    await db.commit()
    return promocion


async def cambiar_activacion(
    db: AsyncSession, *, promocion_id: uuid.UUID, activa: bool, actor: Usuario
):
    """Activar o desactivar una promoción no altera ventas ya congeladas (docs/04)."""
    promocion = await db.get(Promocion, promocion_id)
    if promocion is None:
        raise error_no_encontrado("Promoción")
    antes = auditoria.instantanea(promocion)
    promocion.activa = activa
    auditoria.anotar(
        db,
        actor=actor,
        accion="activar_promocion" if activa else "desactivar_promocion",
        entidad="promocion",
        entidad_id=promocion.id,
        antes=antes,
        despues=promocion,
    )
    await db.commit()
    return promocion
